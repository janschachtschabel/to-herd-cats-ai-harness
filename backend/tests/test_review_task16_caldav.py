"""Review of M10 task 16, R16-6: a copy never writes over a remote object we did not
make. On CalDAV a copy carries the event's UID; a server that refuses a second member
of that UID (`CALDAV:no-uid-conflict`) has our copy written over the member that holds
it (`caldav/writes.py`, right for an event of the mirrored calendar itself, review of
task 15): for a copy that member is her own object, here even an event of the
mirrored calendar."""

from datetime import UTC, datetime

from sqlalchemy import select

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.sync.caldav import resources
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.engine import Outcome, sync_account
from app.modules.calendars.sync.models import CalendarAccount
from tests.factories_calendar_sync import clock, draft, fake, linked, masters
from tests.factories_copies import SINGLE, invite, local_calendar, make_event, user_id
from tests.real_db import RealDb
from tests.support.caldav_stub import WORK, CalDavStub
from tests.support.clock import SettableClock

__all__ = ["clock", "fake"]

NOW = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)


async def test_r16_6_a_copy_never_writes_over_a_member_we_did_not_make(
    real_db: RealDb, fake: object, caldav_egress: CalDavStub, clock: SettableClock
) -> None:
    state = caldav_egress.state
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Treffen", SINGLE
    )
    async with real_db.database.session_factory() as session:
        uid = (await session.get(CalendarEvent, event_id)).uid  # type: ignore[union-attr]
    # The invitation reached her CalDAV calendar by mail before she was invited here.
    theirs = resources.to_ics(
        draft("Treffen (Mail)", datetime(2026, 11, 25, 14, 0), uid=uid, location="Raum 1"),
        now=NOW,
    )
    state.put("from-mail.ics", theirs)
    at = await linked(real_db, None, clock, remote=state.url(WORK), origins=[state.origin])
    provider = CalDavProvider(clock=clock)
    await sync_account(real_db.database, at.account_id, provider, clock)
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Treffen (Mail)"]
    await invite(real_db, event_id, [anna])
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        account.copy_link_id = at.link_id
    state.switches.no_uid_conflict = True
    outcomes = [
        (await sync_account(real_db.database, at.account_id, provider, clock)).outcome
        for _ in range(2)
    ]
    assert state.calendars[WORK].members["from-mail.ics"].body == theirs  # never ours to write
    assert outcomes == [Outcome.SYNCED] * 2
    async with real_db.database.session_factory() as session:
        titles = await session.scalars(
            select(CalendarEvent.title).where(CalendarEvent.calendar_id == at.calendar_id)
        )
        assert list(titles.all()) == ["Treffen (Mail)"]
