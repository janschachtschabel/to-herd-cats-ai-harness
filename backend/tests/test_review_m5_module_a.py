"""Module review of M5 rest, part A (plan Task 7 Step 5): proofs of the findings in
`docs/superpowers/reviews/2026-12-m5-rest-a.md`. Each test fails at the reviewed head
and should pass once its finding is fixed.

MA5-1: the due loop's backfill of conversion rows ends for good, per worker process,
with the first pass that finds fewer than a batch (review M5 RA3-6). Two ordinary
operations make text attachments without a row after that moment, and nothing but a
restart of every worker ever queues them: they show no state, no preview, and neither
the search nor an agent finds their text.

- a rolling update from 1.1.0: the worker of the new release starts, backfills within
  its first cleanup round and is done, while an API process of 1.1.0 still serves
  uploads (the migration is expand-only so that it may); its uploads make no row;
- a restore into the running installation (`restore apply --replace`, the
  administration's replace, the demo's way back) of an archive from before the update
  or from before the backfill was through: the worker only pauses in maintenance and
  keeps its `_backfill_done` and its place (`_backfilled_to`), the restored
  attachments have no rows (and ids before that place).
"""

import uuid

from sqlalchemy import delete

from app.core.models_base import utcnow
from app.modules.wiki.conversion_models import AttachmentConversion
from app.modules.wiki.models import Attachment
from app.worker.due import DueLoop
from tests.real_db import MakeRealClient, RealDb
from tests.support.clock import SettableClock
from tests.test_conversion_backfill import _old_attachments, _queued


async def _as_1_1_0_uploads(real_db: RealDb, like: uuid.UUID) -> uuid.UUID:
    """A text attachment as an API process of 1.1.0 stores it: no conversion row."""
    async with real_db.database.session_factory() as session, session.begin():
        model = await session.get(Attachment, like)
        assert model is not None
        row = Attachment(
            org_id=model.org_id,
            space_id=model.space_id,
            page_id=model.page_id,
            filename="waehrend-des-updates.txt",
            mime="text/plain",
            size=model.size,
            sha256=model.sha256,
            storage_key=model.storage_key,
            uploaded_by_type=model.uploaded_by_type,
            uploaded_by_id=model.uploaded_by_id,
        )
        session.add(row)
        await session.flush()
        return row.id


async def test_ma5_1_an_upload_through_a_1_1_0_api_after_the_backfill_is_still_queued(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    made = await _old_attachments(real_db, make_real_client, texts=3)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow()))
    assert await loop.backfill_conversions() == 3  # the new worker's first round

    # The rollout is not through: an API pod of 1.1.0 takes one more upload.
    late = await _as_1_1_0_uploads(real_db, made[0])

    passes = [await loop.backfill_conversions() for _ in range(3)]  # every ten minutes
    assert late in await _queued(real_db), passes


async def test_ma5_1_attachments_of_a_restored_older_archive_are_queued_again(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    made = await _old_attachments(real_db, make_real_client, texts=3)
    loop = DueLoop(real_db.database, clock=SettableClock(utcnow()))
    assert await loop.backfill_conversions() == 3
    assert await loop.backfill_conversions() == 0

    # A replace puts an archive from before the update back while the worker runs
    # (paused in maintenance, never restarted): the same attachments, no row.
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(delete(AttachmentConversion))

    passes = [await loop.backfill_conversions() for _ in range(3)]
    assert await _queued(real_db) == sorted(made), passes
