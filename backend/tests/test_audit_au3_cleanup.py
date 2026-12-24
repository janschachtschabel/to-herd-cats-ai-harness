"""Audit AU3-1 and AU3-2: the removal of buried files against maintenance and against
the due loop's other parts. They fail at 0126f891."""

import asyncio
import hashlib
from datetime import timedelta
from typing import Any

import pytest

from app.core.models_base import utcnow
from app.core.storage_tombstones import GRACE, StorageTombstone
from app.modules.wiki.attachments import storage_key
from app.worker.due import DueLoop
from tests.real_db import RealDb
from tests.support.clock import SettableClock


async def _buried(real_db: RealDb, count: int) -> list[str]:
    """Tombstones past their grace, of files no attachment uses."""
    org: Any = real_db.org_id
    keys = [storage_key(org, hashlib.sha256(str(n).encode()).hexdigest()) for n in range(count)]
    async with real_db.database.session_factory() as s, s.begin():
        for key in keys:
            s.add(
                StorageTombstone(
                    org_id=org, storage_key=key, buried_at=utcnow() - GRACE - timedelta(hours=1)
                )
            )
    return keys


async def test_au3_1_the_cleanup_stops_deleting_files_once_maintenance_began(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A replace turns maintenance on, waits 10 s and leaves out every file that is
    already there; a cleanup under way must not remove it afterwards."""
    await _buried(real_db, 5)
    deleted: list[tuple[str, bool]] = []
    maintenance = False

    class Store:
        async def delete(self, key: str) -> None:
            nonlocal maintenance
            deleted.append((key, maintenance))
            maintenance = True  # begins while the first file is being removed

    monkeypatch.setattr("app.worker.due_cleanup.get_storage", Store)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow()), paused=lambda: maintenance)
    loop.cleanup_batch = 2
    await loop.remove_buried_files()
    assert [during for _, during in deleted] == [False]


async def test_au3_2_a_slow_store_does_not_hold_up_automations_and_reminders(
    real_db: RealDb, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The loop's next pass over due terms and reminders comes although the store does
    not answer the cleanup's delete."""
    await _buried(real_db, 1)
    asked, passes = asyncio.Event(), 0

    class Store:
        async def delete(self, key: str) -> None:
            asked.set()
            await asyncio.Event().wait()

    async def counted(self: DueLoop) -> int:
        nonlocal passes
        passes += 1
        return 0

    monkeypatch.setattr("app.worker.due_cleanup.get_storage", Store)
    monkeypatch.setattr("app.worker.due.POLL_SECONDS", 0.05)
    monkeypatch.setattr(DueLoop, "pass_once", counted)
    task = asyncio.create_task(DueLoop(real_db.database).serve(asyncio.Event()))
    try:
        await asyncio.wait_for(asked.wait(), 10)
        before = passes
        await asyncio.sleep(1)
        assert passes > before
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
