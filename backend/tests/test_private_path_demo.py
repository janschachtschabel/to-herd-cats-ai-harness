"""The demo's load keeps its secrets (plan Schlusspaket invariant S1): neither the demo
people's password nor the value of the session cookie the task signs in with appears in
`audit_log`, `event_outbox`, `demo_load`, `notification`, any log line or any answer,
after a failed and a successful load; the request's model never shows the password."""

import logging
import uuid
from pathlib import Path

import pytest
from httpx import Response
from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import Database
from app.demo import runner
from app.demo.schemas import DemoLoadIn
from app.modules.backups.models import BackupState
from app.modules.backups.repository import BackupRunRepository
from tests.factories_demo import PEOPLE_PASSWORD, DemoBench, demo_bench, worker

__all__ = ["demo_bench", "worker"]
TABLES = ("audit_log", "event_outbox", "demo_load", "notification", "backup_run")


async def _rows_as_text(bench: DemoBench) -> str:
    async with bench.db.database.session_factory() as session:
        found = [
            str(row)
            for table in TABLES
            for row in (await session.scalars(text(f"SELECT t::text FROM {table} t"))).all()
        ]
    return "\n".join(found)


def test_the_request_never_shows_the_password() -> None:
    body = DemoLoadIn.model_validate({"people_password": PEOPLE_PASSWORD})
    assert PEOPLE_PASSWORD not in repr(body)
    assert PEOPLE_PASSWORD not in str(body)
    assert PEOPLE_PASSWORD not in body.model_dump_json()


async def test_the_password_and_the_session_appear_nowhere(
    demo_bench: DemoBench,
    worker: None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    tokens: list[str] = []
    opened = runner._open_session  # noqa: SLF001 (the task's session, captured)

    async def _recorded(db: Database, org_id: uuid.UUID, owner_id: uuid.UUID) -> str | None:
        token = await opened(db, org_id, owner_id)
        tokens.extend([token] if token else [])
        return token

    monkeypatch.setattr(runner, "_open_session", _recorded)
    monkeypatch.setattr(runner, "BACKUP_POLL_SECONDS", 0.05)
    answers: list[Response] = []

    # A failed load (its backup failed), then a successful one.
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path)
    answers.append(await demo_bench.load())
    async with demo_bench.db.database.session_factory() as session:
        backups = BackupRunRepository(session)
        (run,) = await backups.latest(demo_bench.db.org_id, 1)
        await backups.finish(run.id, state=BackupState.FAILED, at=run.started_at)
        await session.commit()
    assert (await demo_bench.wait())["state"] == "failed"
    monkeypatch.setattr(get_settings(), "backup_dir", tmp_path / "not-mounted")
    answers.append(await demo_bench.load())
    assert (await demo_bench.wait())["state"] == "done"
    answers.append(await demo_bench.owner.get("/api/admin/demo"))
    answers.append(await demo_bench.owner.post("/api/admin/demo/lock-people"))

    assert len(tokens) == 1  # the failed load never signed in
    secrets = (PEOPLE_PASSWORD, tokens[0])
    stored = await _rows_as_text(demo_bench)
    assert "demo.loaded" in stored and "demo.load_failed" in stored  # not vacuous
    logged = caplog.text + "\n".join(str(r.__dict__) for r in caplog.records)
    assert "demo.load_failed" in logged
    for secret in secrets:
        assert secret not in stored
        assert secret not in logged
        for answer in answers:
            assert secret not in answer.text
            assert secret not in str(answer.headers)
