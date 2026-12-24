"""Audit AU3-5: reading an archive back (several GiB of SHA-256) and the event loop of
the process that does it: the worker ("Jetzt sichern") and the API ("Einspielen"). It
fails at 0126f891."""

import threading
from pathlib import Path

import pytest

from app.ops import archive as archives
from app.ops.replace import replace_running
from tests.factories_restore import AT, Target, make_archive, source_settings
from tests.real_db import RealDb
from tests.replace_helpers import NAME, running
from tests.support.clock import SettableClock

READERS = ("app.ops.backup.verify_archive", "app.ops.restore_checks.verify_archive")


@pytest.fixture
def on_the_loop(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Which readings ran in the event loop's own thread."""
    loop, seen = threading.get_ident(), list[str]()

    for name in READERS:

        def reading(path: Path, name: str = name) -> list[str]:
            if threading.get_ident() == loop:
                seen.append(name)
            return archives.verify_archive(path)

        monkeypatch.setattr(name, reading)
    return seen


async def test_au3_5_a_backup_reads_its_archive_back_off_the_event_loop(
    real_db: RealDb, tmp_path: Path, data_dir: Path, on_the_loop: list[str]
) -> None:
    await make_archive(source_settings(tmp_path, data_dir))
    assert on_the_loop == []


async def test_au3_5_a_replace_reads_archives_off_the_event_loop(
    real_db: RealDb, target: Target, tmp_path: Path, data_dir: Path, on_the_loop: list[str]
) -> None:
    archive = await make_archive(source_settings(tmp_path, data_dir))
    await running(target, archive)
    on_the_loop.clear()
    await replace_running(
        target.settings,
        archive,
        confirm=NAME,
        without_secrets=False,
        clock=SettableClock(AT),
        drain_seconds=0,
    )
    assert on_the_loop == []
