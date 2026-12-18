"""How a load of the demo ends when something is missing (plan Schlusspaket Task 3,
decision 8, review focus 1 and 2): without a worker it fails and says so, a load whose
process ended reads as interrupted, a failed backup loads nothing, and what was made
stays (a new load only once the demo people are gone, by restoring the backup)."""

import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import select, text

from app.core.config import get_settings
from app.core.principal import SystemRole
from app.demo import runner, service
from app.demo.models import DemoLoad, DemoState
from app.demo.repository import DemoRepository
from app.modules.audit.models import AuditLog
from app.modules.backups.models import BackupState
from app.modules.backups.repository import BackupRunRepository
from app.modules.users.models import User
from tests.factories_demo import DemoBench, demo_bench, worker
from tests.support.clock import SettableClock

__all__ = ["demo_bench", "worker"]

AT = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)


async def _audits(bench: DemoBench) -> list[tuple[str, dict[str, object]]]:
    async with bench.db.database.session_factory() as session:
        rows = await session.execute(
            select(AuditLog.action, AuditLog.details)
            .where(AuditLog.action.like("demo.%"))
            .order_by(AuditLog.id)
        )
        return [(action, details or {}) for action, details in rows.all()]


async def _demo_people(bench: DemoBench) -> int:
    async with bench.db.database.session_factory() as session:
        query = text("SELECT count(*) FROM app_user WHERE email LIKE '%@demo.example'")
        return int(await session.scalar(query) or 0)


async def test_without_a_worker_the_load_fails_and_says_so(
    demo_bench: DemoBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner, "WAIT_SECONDS", 0.2)
    assert (await demo_bench.load()).status_code == 202
    load = await demo_bench.wait()
    assert load["state"] == "failed"
    assert load["error_code"] == "demo.worker_missing"
    assert load["step"] == "messaging"
    assert load["finished_at"] is not None
    failed = ("demo.load_failed", {"step": "messaging", "code": "demo.worker_missing"})
    assert (await _audits(demo_bench))[-1] == failed
    # What was made stays; another load waits until the backup before is restored.
    assert await _demo_people(demo_bench) == 3
    again = await demo_bench.load()
    assert again.status_code == 409 and again.json()["error"]["code"] == "demo.exists"


async def _row(bench: DemoBench, started: datetime, step: str = "tickets") -> None:
    async with bench.db.database.session_factory() as session:
        owner = await session.scalar(select(User).where(User.email == bench.db.owner_email))
        assert owner is not None
        session.add(
            DemoLoad(
                org_id=bench.db.org_id,
                state=DemoState.RUNNING,
                step=step,
                requested_by=owner.id,
                started_at=started,
            )
        )
        await session.commit()


async def test_a_load_left_running_reads_as_interrupted(
    demo_bench: DemoBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = SettableClock(AT)
    monkeypatch.setattr(service, "CLOCK", clock)
    await _row(demo_bench, AT - timedelta(minutes=59))
    load = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
    assert (load["state"], load["error_code"]) == ("running", None)
    refused = await demo_bench.load()
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "demo.running"

    clock.advance(timedelta(minutes=2))  # 61 minutes after it began (`STALE` 60)
    load = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
    assert (load["state"], load["error_code"], load["step"]) == (
        "interrupted",
        "demo.interrupted",
        "tickets",
    )
    async with demo_bench.db.database.session_factory() as session:  # it made people
        session.add(
            User(
                org_id=demo_bench.db.org_id,
                email="anna.nord@demo.example",
                name="Anna Nord",
                system_role=SystemRole.MEMBER,
            )
        )
        await session.commit()
    again = await demo_bench.load()
    assert again.status_code == 409 and again.json()["error"]["code"] == "demo.exists"


async def test_a_restore_since_it_began_interrupts_it(
    demo_bench: DemoBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The backup before a load holds its row `running`: once restored, the load reads
    as interrupted at once, and with its people gone a new one may start."""
    monkeypatch.setattr(runner, "WAIT_SECONDS", 0.2)
    await _row(demo_bench, datetime.now(UTC) - timedelta(minutes=1))
    async with demo_bench.db.database.session_factory() as session:
        session.add(
            AuditLog(
                org_id=demo_bench.db.org_id,
                actor_type="system",
                actor_id=demo_bench.db.org_id,
                action="backup.restored",
                target_type="organization",
                target_id=demo_bench.db.org_id,
            )
        )
        await session.commit()
    load = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
    assert load["state"] == "interrupted"
    assert (await demo_bench.load()).status_code == 202
    assert (await demo_bench.wait())["error_code"] == "demo.worker_missing"


async def test_the_backup_before_restored_reads_as_restored(
    demo_bench: DemoBench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review RM-9: the archive made before a load holds its row `running` at the step
    `backup`; restored, nothing of the demo is there, so the load reads `restored` (no
    code), never as interrupted with something left; a new load may start."""
    monkeypatch.setattr(runner, "WAIT_SECONDS", 0.2)
    await _row(demo_bench, datetime.now(UTC) - timedelta(minutes=1), step="backup")
    async with demo_bench.db.database.session_factory() as session:
        session.add(
            AuditLog(
                org_id=demo_bench.db.org_id,
                actor_type="system",
                actor_id=demo_bench.db.org_id,
                action="backup.restored",
                target_type="organization",
                target_id=demo_bench.db.org_id,
            )
        )
        await session.commit()
    load = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
    assert (load["state"], load["error_code"]) == ("restored", None)
    assert (await demo_bench.load()).status_code == 202
    assert (await demo_bench.wait())["error_code"] == "demo.worker_missing"


async def test_a_failed_backup_loads_nothing(
    demo_bench: DemoBench, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path)
    monkeypatch.setattr(runner, "BACKUP_POLL_SECONDS", 0.05)
    answer = await demo_bench.load()
    assert answer.status_code == 202, answer.text
    assert answer.json()["step"] == "backup"
    async with demo_bench.db.database.session_factory() as session:
        backups = BackupRunRepository(session)
        (run,) = await backups.latest(demo_bench.db.org_id, 1)
        assert run.state == BackupState.RUNNING  # requested, a worker makes it
        await backups.finish(
            run.id, state=BackupState.FAILED, at=AT, error_code="backup.dump_failed"
        )
        await session.commit()
    load = await demo_bench.wait()
    assert (load["state"], load["error_code"], load["step"]) == (
        "failed",
        "demo.backup_failed",
        "backup",
    )
    assert load["archive"] is None
    assert await _demo_people(demo_bench) == 0
    actions = [action for action, _ in await _audits(demo_bench)]
    assert actions == ["demo.load_requested", "demo.load_failed"]


async def test_the_backup_before_is_kept(
    demo_bench: DemoBench, worker: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path)
    monkeypatch.setattr(runner, "BACKUP_POLL_SECONDS", 0.05)
    assert (await demo_bench.load()).status_code == 202
    archive = "herd-20261217T090000Z-1.0.0.tar"
    (tmp_path / archive).write_bytes(b"")  # review G3-1: shown only while it is there
    async with demo_bench.db.database.session_factory() as session:
        backups = BackupRunRepository(session)
        (run,) = await backups.latest(demo_bench.db.org_id, 1)
        await backups.finish(run.id, state=BackupState.OK, at=AT, archive=archive)
        await session.commit()
    load = await demo_bench.wait()
    assert (load["state"], load["archive"]) == ("done", archive)


async def test_the_runner_writes_only_its_own_running_load(demo_bench: DemoBench) -> None:
    """Review RW2-3/RW2-5: a task's write is fenced by its organisation, the row's
    `running` state and the moment its load began; a load that took the row over (a
    new `started_at`) or ended is never written by the older task."""
    await _row(demo_bench, AT)
    async with demo_bench.db.database.session_factory() as session, session.begin():
        repo = DemoRepository(session)
        load = await repo.get(demo_bench.db.org_id)
        assert load is not None
        other_org = uuid.uuid4()
        assert not await repo.change(other_org, load.id, AT, step="calendar")
        later = AT + timedelta(seconds=1)
        assert not await repo.change(demo_bench.db.org_id, load.id, later, step="calendar")
        assert await repo.change(demo_bench.db.org_id, load.id, AT, state=DemoState.FAILED)
        assert not await repo.change(demo_bench.db.org_id, load.id, AT, step="calendar")
    async with demo_bench.db.database.session_factory() as session:
        stored = await DemoRepository(session).get(demo_bench.db.org_id)
        assert stored is not None
        assert (stored.state, stored.step) == (DemoState.FAILED, "tickets")
