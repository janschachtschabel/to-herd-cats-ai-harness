"""Review M10b-A-6: the deletions at the end of a full read go in bounded batches,
each in a transaction of its own; the link keeps its new token and `DELETIONS_LEFT`
while some are left, and a later round goes on there."""

from datetime import datetime

import pytest

from app.modules.calendars.sync import pull
from tests.factories_calendar_sync import (
    clock,
    draft,
    event_links,
    fake,
    link_of,
    linked,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


async def test_a_full_reads_deletions_go_in_batches_across_rounds(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    at = await linked(real_db, fake, clock)
    ids = [fake.add(at.remote, draft(f"T{n}", datetime(2026, 11, 23 + n, 10, 0))) for n in range(5)]
    keep = fake.add(at.remote, draft("Bleibt", datetime(2026, 11, 30, 10, 0)))
    await sync(real_db, fake, at, clock)
    assert len(await masters(real_db, at.calendar_id)) == 6
    for rid in ids:  # gone without a trace: only a full read finds out
        del fake.remote[at.remote].objects[rid]
    fake.expire(at.remote)
    monkeypatch.setattr(pull, "UNMET_BATCH", 2)
    monkeypatch.setattr(pull, "PAGES_PER_ROUND", 3)  # the expiry, a page, a batch
    first = await sync(real_db, fake, at, clock)
    assert first.outcome == "synced" and first.counts["full_read"] == 1
    assert first.counts["delete_local"] == 4
    left = await link_of(real_db, at.link_id)
    assert left.sync_page == pull.DELETIONS_LEFT and left.sync_token is not None
    assert len(await masters(real_db, at.calendar_id)) == 2
    second = await sync(real_db, fake, at, clock)
    assert second.counts["delete_local"] == 1 and second.counts["full_read"] == 0
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Bleibt"]
    done = await link_of(real_db, at.link_id)
    assert done.sync_page is None and done.sync_token == left.sync_token
    assert [link.remote_id for link in await event_links(real_db, at.link_id)] == [keep]


async def test_an_unmet_event_left_standing_is_not_taken_again_in_that_read(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A deletion the batch does not carry out (here: refused by the database) counts
    as met, so the batches move on and the read ends."""
    at = await linked(real_db, fake, clock)
    ids = [fake.add(at.remote, draft(f"T{n}", datetime(2026, 11, 23 + n, 10, 0))) for n in range(3)]
    await sync(real_db, fake, at, clock)
    for rid in ids:
        del fake.remote[at.remote].objects[rid]
    fake.expire(at.remote)
    monkeypatch.setattr(pull, "UNMET_BATCH", 1)
    real_apply = pull.apply_item

    async def refuse_the_first(r, session, actor, link, item):  # type: ignore[no-untyped-def]
        if item.remote_id == ids[0]:
            from sqlalchemy.exc import IntegrityError

            raise IntegrityError("refused", None, Exception())
        await real_apply(r, session, actor, link, item)

    monkeypatch.setattr(pull, "apply_item", refuse_the_first)
    result = await sync(real_db, fake, at, clock)
    assert result.counts["delete_local"] == 2 and result.counts["skipped_rejected"] == 1
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["T0"]
    assert (await link_of(real_db, at.link_id)).sync_page is None
