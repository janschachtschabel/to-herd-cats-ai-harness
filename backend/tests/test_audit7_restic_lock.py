"""Audit 7, AU7-2: a restic run that was killed (a redeploy, an OOM, the CronJob's
deadline) leaves its lock in the repository. Nothing here ever runs `restic unlock`, so
every later `forget --prune` is refused and the offsite state stays `failed`.

Needs restic on PATH, as `test_backup_offsite_restic.py`.
"""

import os
import subprocess
import time
from datetime import timedelta
from pathlib import Path

import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.modules.backups.models import OffsiteState
from app.ops.archive import sidecar_of
from app.ops.offsite import push_offsite, restic_env
from app.ops.retention import KeepRule
from tests.support.clock import SettableClock
from tests.test_backup_offsite_restic import DAY, PASSWORD, _restic


async def test_a_killed_restic_run_does_not_stop_offsite_backups_for_good(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    restic = _restic()
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    settings = Settings(
        backup_offsite_repository=str(tmp_path / "repo"),
        backup_offsite_password=SecretStr(PASSWORD),
    )
    env = restic_env(settings, os.environ)
    backups = tmp_path / "backups"
    backups.mkdir()

    async def push(day: int) -> OffsiteState:
        at = DAY + timedelta(days=day)
        archive = backups / f"herd-{at:%Y%m%dT%H%M%SZ}-1.0.0.tar"
        archive.write_bytes(os.urandom(1024))
        sidecar_of(archive).write_text("{}")
        rule = KeepRule(daily=1, weekly=0, monthly=0)
        return await push_offsite(settings, archive, rule, SettableClock(at))

    assert await push(0) == OffsiteState.OK

    killed = subprocess.Popen(  # noqa: S603, ASYNC220
        [restic, "backup", "--stdin"], env=env, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL
    )
    try:
        locks = tmp_path / "repo" / "locks"
        deadline = time.monotonic() + 30
        while not any(locks.iterdir()):
            assert time.monotonic() < deadline, "restic took no lock"
            time.sleep(0.1)  # noqa: ASYNC251
    finally:
        killed.kill()
        killed.wait()  # noqa: ASYNC222
    assert any(locks.iterdir())

    assert await push(1) == OffsiteState.OK
