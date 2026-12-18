"""Text attachments uploaded before conversions were kept (plan M5 rest, decision 5,
task 3): the due loop's cleanup queues them, at most every BACKFILL_EVERY_SECONDS one
batch of BACKFILL_BATCH, oldest first; a failure of that part stops no other part."""

import time
import uuid
from datetime import timedelta

import pytest
from sqlalchemy import delete, func, select

from app.core.models_base import utcnow
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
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
