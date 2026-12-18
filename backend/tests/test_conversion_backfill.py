"""Text attachments uploaded before conversions were kept (plan M5 rest, decision 5,
task 3): the due loop's cleanup queues them, at most every BACKFILL_EVERY_SECONDS one
batch of BACKFILL_BATCH, oldest first; a failure of that part stops no other part."""

import asyncio
import time
import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import delete, func, select, text

from app.core.models_base import utcnow
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.conversion_repository import ConversionRepository
from app.modules.wiki.models import Attachment
from app.worker import due_cleanup
from app.worker.due import DueLoop
from tests.factories import login
from tests.factories_conversion import team_page, uploaded
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock


async def _old_attachments(
    real_db: RealDb, make_real_client: MakeRealClient, texts: int, images: int = 0
) -> list[uuid.UUID]:
    """`texts` text attachments and `images` pictures with no conversion row, as
    before the conversion; the texts' ids in the order they were made."""
    owner = await make_real_client()
    await login(owner, real_db.owner_email)
    page = await team_page(owner)
    first = await uploaded(owner, page, "erste.txt", b"eins\n")
    async with real_db.database.session_factory() as session, session.begin():
        model = await session.get(Attachment, uuid.UUID(first["id"]))
        assert model is not None
        made = [model.id]
        for n in range(1, texts + images):
            text = n < texts
            row = Attachment(
                org_id=model.org_id,
                space_id=model.space_id,
                page_id=model.page_id,
                filename=f"alt-{n}.txt" if text else f"bild-{n}.png",
                mime="text/plain" if text else "image/png",
                size=model.size,
                sha256=model.sha256,
                storage_key=model.storage_key,
                uploaded_by_type=model.uploaded_by_type,
                uploaded_by_id=model.uploaded_by_id,
            )
            session.add(row)
            await session.flush()
            if text:
                made.append(row.id)
        await session.execute(delete(AttachmentConversion))
    return made


async def _queued(real_db: RealDb) -> list[uuid.UUID]:
    async with real_db.database.session_factory() as session:
        rows = await session.scalars(
            select(AttachmentConversion.attachment_id)
            .where(AttachmentConversion.state == ConversionState.QUEUED.value)
            .order_by(AttachmentConversion.attachment_id)
        )
        return list(rows)


async def test_old_text_files_are_queued_in_three_passes(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    made = await _old_attachments(real_db, make_real_client, texts=450, images=3)
    now = utcnow()
    loop = DueLoop(real_db.database, clock=SettableClock(now))
    assert [await loop.backfill_conversions() for _ in range(4)] == [200, 200, 50, 0]
    assert await _queued(real_db) == sorted(made)  # never a picture
    async with real_db.database.session_factory() as session:
        due = await session.scalar(
            select(func.count()).where(AttachmentConversion.next_attempt_at == now)
        )
    assert due == 450


async def test_the_oldest_come_first(real_db: RealDb, make_real_client: MakeRealClient) -> None:
    made = await _old_attachments(real_db, make_real_client, texts=250)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow()))
    assert await loop.backfill_conversions() == 200
    assert await _queued(real_db) == sorted(made)[:200]


async def test_the_cleanup_backfills_at_most_every_ten_minutes(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _old_attachments(real_db, make_real_client, texts=3)
    monkeypatch.setattr(due_cleanup, "BACKFILL_BATCH", 1)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow()))
    counts = []
    for ago in (None, 120.0, 600.0):
        if ago is not None:  # the last pass that long ago
            loop._last_backfill = time.monotonic() - ago
        loop._last_cleanup = None  # the other parts every minute; this one not
        await loop.cleanup_if_due()
        counts.append(len(await _queued(real_db)))
    assert counts == [1, 1, 2]


async def test_a_failing_backfill_stops_no_other_part(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await _old_attachments(real_db, make_real_client, texts=1)
    ran: list[str] = []

    async def failing(self: DueLoop) -> int:
        raise RuntimeError("down")

    async def expiry(*args: object, **kwargs: object) -> None:
        ran.append("expiry")

    monkeypatch.setattr(DueLoop, "backfill_conversions", failing)
    monkeypatch.setattr(due_cleanup, "run_upkeep", expiry)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow() + timedelta(seconds=1)))
    with pytest.raises(RuntimeError):
        await loop.cleanup_if_due()
    assert ran == ["expiry"]
    failed = [r for r in caplog.records if r.getMessage() == "due.cleanup_part_failed"]
    assert [getattr(r, "part", None) for r in failed] == ["conversion_backfill"]


async def test_a_walk_reads_on_and_begins_again_once_it_ended(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review M5 RA3-6: each pass reads on from the last attachment it queued; once one
    found fewer than a batch the walk ended, and the next pass begins a new walk from
    the start (module review MA5-1: rows that went missing since, from a 1.1.0 API
    during the rollout or a restored archive, are queued; the cleanup asks only every
    BACKFILL_REWALK_SECONDS then)."""
    made = await _old_attachments(real_db, make_real_client, texts=250)
    asked: list[uuid.UUID | None] = []
    real = ConversionRepository.backfill

    async def watched(
        self: ConversionRepository, mimes: Sequence[str], now: datetime, limit: int, **kw: Any
    ) -> list[uuid.UUID]:
        asked.append(kw.get("after"))
        return await real(self, mimes, now, limit, **kw)

    monkeypatch.setattr(ConversionRepository, "backfill", watched)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow()))
    assert [await loop.backfill_conversions() for _ in range(4)] == [200, 50, 0, 0]
    assert asked == [None, sorted(made)[199], None, None]


async def test_an_ended_walk_begins_again_only_hourly(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Module review MA5-1: while a walk runs the cleanup asks every
    BACKFILL_EVERY_SECONDS; once it ended, every BACKFILL_REWALK_SECONDS."""
    await _old_attachments(real_db, make_real_client, texts=2)
    passes: list[int] = []
    real = DueLoop.backfill_conversions

    async def counted(self: DueLoop) -> int:
        made = await real(self)
        passes.append(made)
        return made

    monkeypatch.setattr(DueLoop, "backfill_conversions", counted)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow()))
    for ago in (None, 600.0, 3599.0, 3600.0):
        if ago is not None:
            loop._last_backfill = time.monotonic() - ago
        loop._last_cleanup = None
        await loop.cleanup_if_due()
    assert passes == [2, 0]  # the walk ended at once; the next only after an hour
    assert due_cleanup.BACKFILL_REWALK_SECONDS == 3600.0


async def test_the_end_of_maintenance_begins_a_new_walk_at_once(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    """Module review MA5-1: a restore or replace runs in maintenance; once it ends the
    loop forgets its walk and its last pass, so the restored attachments are queued in
    the first round after it."""
    made = await _old_attachments(real_db, make_real_client, texts=3)
    paused = [False]
    loop = DueLoop(
        real_db.database, clock=SettableClock(utcnow()), paused=lambda: paused[0]
    )
    await loop.round()
    assert await _queued(real_db) == sorted(made)
    paused[0] = True
    await loop.round()
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(delete(AttachmentConversion))  # the archive had none
    paused[0] = False
    await loop.round()
    assert await _queued(real_db) == sorted(made)


async def test_a_deletion_meanwhile_never_fails_the_batch(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    """Review M5 RA3-5: an attachment deleted while the backfill reads it is passed
    over, never an error of the whole batch."""
    made = await _old_attachments(real_db, make_real_client, texts=3)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow()))
    async with real_db.database.session_factory() as deleting, deleting.begin():
        await deleting.execute(delete(Attachment).where(Attachment.id == made[0]))
        backfill = asyncio.ensure_future(loop.backfill_conversions())
        await _waits_for_a_lock(real_db)
    assert await backfill == 2
    assert await _queued(real_db) == sorted(made[1:])


async def _waits_for_a_lock(real_db: RealDb) -> None:
    for _ in range(500):
        async with real_db.database.session_factory() as session:
            waiting = await session.scalar(
                text(
                    "SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' "
                    "AND datname = current_database()"
                )
            )
        if waiting:
            return
        await asyncio.sleep(0.01)
    raise AssertionError("the backfill never waited for the deletion")
