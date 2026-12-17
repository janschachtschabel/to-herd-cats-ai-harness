"""Whole-app review, angle 3, finding G3-1: the archive made before a demo load is the
only way back (plan Schlusspaket decision 5; `docs/SICHERUNG.md` „Die Wege zurück“),
and the page names it as such. The next good backup of the same UTC day removes it
(`ops/retention.py` keeps the newest archive of a day), while `GET /api/admin/demo`
goes on offering it. Whatever the page names as the way back must be there."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pydantic import SecretStr

from app.core.config import Settings, get_settings
from app.modules.backups.jobs import BackupJobLoop
from app.modules.backups.models import BackupState, BackupTrigger
from app.ops.cli_run import run_backup
from tests.factories_demo import DemoBench, demo_bench, worker
from tests.support.clock import SettableClock

__all__ = ["demo_bench", "worker"]

NOON = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)


@pytest.fixture
def settings(tmp_path: Path, data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    backups = tmp_path / "backups"
    backups.mkdir()
    monkeypatch.setattr(get_settings(), "backup_dir", backups)
    return Settings(
        database_url=get_settings().test_database_url,
        backup_dir=backups,
        data_dir=data_dir,
        secret_key=SecretStr("s" * 40),
    )


async def test_the_way_back_the_page_names_outlives_the_next_backup_of_the_day(
    demo_bench: DemoBench, worker: None, settings: Settings
) -> None:
    assert (await demo_bench.load()).status_code == 202
    jobs = BackupJobLoop(
        demo_bench.db.database,
        settings=lambda: settings,
        clock=SettableClock(NOON),
        paused=lambda: False,
    )
    assert await jobs.once() == BackupState.OK  # the worker takes the request up
    load = await demo_bench.wait()
    assert load["state"] == "done", load
    before = settings.backup_dir / load["archive"]
    assert before.is_file()

    # An hour later, the same UTC day: a scheduled backup (or „Jetzt sichern“).
    later = SettableClock(NOON + timedelta(hours=1))
    outcome = await run_backup(settings, later, trigger=BackupTrigger.SCHEDULE)
    assert outcome.state == BackupState.OK

    shown = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
    named = shown["archive"]
    assert named is None or (settings.backup_dir / named).is_file(), (
        f"the page offers {named} as the way back, and the day's next backup removed it"
    )


async def test_an_archive_gone_is_no_way_back(
    demo_bench: DemoBench, worker: None, settings: Settings
) -> None:
    assert (await demo_bench.load()).status_code == 202
    jobs = BackupJobLoop(
        demo_bench.db.database,
        settings=lambda: settings,
        clock=SettableClock(NOON),
        paused=lambda: False,
    )
    assert await jobs.once() == BackupState.OK
    load = await demo_bench.wait()
    assert load["archive"] is not None
    (settings.backup_dir / load["archive"]).unlink()  # removed by hand
    shown = (await demo_bench.owner.get("/api/admin/demo")).json()["load"]
    assert shown["archive"] is None
