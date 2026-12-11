"""What a link holds back (plan M10 task 13c, re-check RC13b-2): a change made here
that a round gave up (`calendar_sync.remote_refused`: the provider holds a state the
read did not take, so no ETag to send under) counts on the link until a read takes a
remote state."""

import uuid

from app.modules.calendars.sync.links import LinkService
from app.modules.calendars.sync.local import person
from tests.factories_calendar_sync import Linked, change, clock, draft, fake, linked, masters, sync
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


async def _held_back(real_db: RealDb, at: Linked) -> int:
    async with real_db.database.session_factory() as session:
        actor = await person(session, at.user_id)

        async def between() -> None:
            raise AssertionError("no provider is asked to read a link")

        listed = await LinkService(session, between=between).get(actor, at.link_id)
        assert listed.link.id == at.link_id
        return listed.held_back


async def test_a_change_the_provider_refuses_counts_as_held_back_until_a_read_takes_one(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    uid = f"{uuid.uuid4()}@remote.example.com"
    rid = fake.add(at.remote, draft("Dort", uid=uid))
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    assert await _held_back(real_db, at) == 0
    fake.edit(at.remote, rid, draft("Dort, sehr lang", uid=uid, hours=24 * 400))
    await sync(real_db, fake, at, clock)  # the import refuses it
    await change(real_db, event.id, title="Hier geändert")
    for _ in range(3):
        result = await sync(real_db, fake, at, clock)
    assert result.counts["calendar_sync.remote_refused"] == 1
    assert await _held_back(real_db, at) == 1
    fake.edit(at.remote, rid, draft("Dort, wieder kurz", uid=uid))
    await sync(real_db, fake, at, clock)
    assert await _held_back(real_db, at) == 0
