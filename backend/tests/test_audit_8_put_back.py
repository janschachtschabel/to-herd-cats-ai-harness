"""Audit AU8: what a replace does when the storage fails while it puts files back."""

import hashlib
import logging
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select

from app.core.storage import LocalStorage, StorageUnavailable
from app.modules.audit.models import AuditLog
from app.modules.wiki.attachments import storage_key
from app.ops import replace, replace_steps
from app.ops.cli import run
from app.ops.replace_steps import Plan
from tests.factories import login
from tests.factories_restore import AT, Target, make_archive, source_settings
from tests.real_db import MakeRealClient, RealDb
from tests.replace_helpers import NAME, rows, running
from tests.support.clock import SettableClock
from tests.test_wiki_attachment_commit import PNG, _page_with


@pytest.mark.parametrize("refused", [1, 9])
async def test_a_replace_puts_back_the_rest_and_says_what_is_missing(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    target: Target,
    tmp_path: Path,
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    refused: int,
) -> None:
    """One file the storage refuses keeps no other from being put back; a storage that
    refuses one after another is not asked for each of them (maintenance waits)."""
    owner = await make_real_client()
    await login(owner, real_db.owner_email)
    contents = [PNG + bytes([n]) for n in range(9)]
    for n, content in enumerate(contents):
        await _page_with(owner, (f"{n}.png", content))
    archive = await make_archive(source_settings(tmp_path, data_dir))
    await running(target, archive)
    org = real_db.org_id
    keys = [storage_key(org, hashlib.sha256(c).hexdigest()) for c in contents]  # type: ignore[arg-type]
    swapped, put = replace.swap, LocalStorage.put
    asked: list[str] = []

    async def failing(
        self: LocalStorage, key: str, chunks: AsyncIterator[bytes], **more: Any
    ) -> None:
        asked.append(key)
        if len(asked) <= refused:
            raise StorageUnavailable("timeout")
        await put(self, key, chunks, **more)

    async def swap(plan: Plan) -> None:
        for key in keys:
            (target.settings.data_dir / key).unlink()
        await swapped(plan)
        monkeypatch.setattr(LocalStorage, "put", failing)

    monkeypatch.setattr(replace, "swap", swap)
    monkeypatch.setattr(replace, "DRAIN_SECONDS", 0)
    argv = ["restore", "apply", str(archive), "--replace", "--confirm", NAME, "--allow-superuser"]
    with caplog.at_level(logging.WARNING):
        assert await run(argv, target.settings, SettableClock(AT)) == 0
    missing = 1 if refused == 1 else len(keys)
    assert len(asked) == (len(keys) if refused == 1 else replace_steps.GIVE_UP_AFTER)
    there = target.files()
    assert sum(key not in there for key in keys) == missing
    (record,) = [r for r in caplog.records if r.message == "backup.restore_files_missing"]
    assert vars(record)["count"] == missing
    assert set(vars(record)["keys"]) == {key for key in keys if key not in there}
    details = select(AuditLog.details).where(AuditLog.action == "backup.restored")
    ((found,),) = await rows(target.settings, details)
    assert found["files_missing"] == missing
    assert f"{missing} files" in capsys.readouterr().out
