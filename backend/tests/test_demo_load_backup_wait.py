"""The backup before a load is made by a worker (review RM-5): a request no worker takes
up within `runner.TAKE_UP_SECONDS` (a minute) ends the load `demo.worker_missing` at
step „Sicherung“, not after the backup's 15 minutes as `demo.backup_failed`. A backup
that holds the backup lock (another one runs first) is being worked on: the load waits."""

import asyncio
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.core.config import get_settings
from app.demo import runner
from app.modules.backups.models import BackupState
from app.modules.backups.repository import (
    BackupRunRepository,
    hold_backup_lock,
    release_backup_lock,
)
from tests.factories_demo import DemoBench, demo_bench, worker

__all__ = ["demo_bench", "worker"]

AT = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)


@pytest.fixture
def quick(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path)
    monkeypatch.setattr(runner, "BACKUP_POLL_SECONDS", 0.05)
    monkeypatch.setattr(runner, "TAKE_UP_SECONDS", 0.3)


async def test_a_backup_no_worker_takes_up_ends_the_load_worker_missing(
    demo_bench: DemoBench, quick: None
) -> None:
    answer = await demo_bench.load()
    assert answer.status_code == 202, answer.text
    load = await demo_bench.wait()
    assert (load["state"], load["error_code"], load["step"]) == (
        "failed",
        "demo.worker_missing",
        "backup",
    )


async def test_while_a_backup_holds_the_lock_the_load_waits(
    demo_bench: DemoBench, worker: None, quick: None
) -> None:
    async with demo_bench.db.database.engine.connect() as holder:
        assert await hold_backup_lock(holder)
        try:
            assert (await demo_bench.load()).status_code == 202
            for _ in range(20):  # well past TAKE_UP_SECONDS
                state = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
                assert state["state"] == "running", state
                await asyncio.sleep(0.05)
            async with demo_bench.db.database.session_factory() as session:
                backups = BackupRunRepository(session)
                (run,) = await backups.latest(demo_bench.db.org_id, 1)
                archive = "herd-20261217T090000Z-1.0.0.tar"
                (get_settings().backup_dir / archive).write_bytes(b"")
                await backups.finish(run.id, state=BackupState.OK, at=AT, archive=archive)
                await session.commit()
        finally:
            await release_backup_lock(holder)
    load = await demo_bench.wait()
    assert (load["state"], load["archive"]) == ("done", "herd-20261217T090000Z-1.0.0.tar")
