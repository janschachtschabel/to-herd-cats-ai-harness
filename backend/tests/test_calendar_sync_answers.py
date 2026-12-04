"""Her own answer on a linked event (plan M10 decision 12, I12, task 14): the provider's
`self` attendee (`Content.own`) becomes her attendee row here, never an address; her
answer here is reconciled content (the hash), so it goes out; someone else's answer
of the system sends nothing (M5). An item the provider could not read is skipped and
never taken as gone."""

from dataclasses import replace

from sqlalchemy import select

from app.core.principal import PrincipalType
from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.attendee_models import CalendarEventAttendee
from app.modules.calendars.ical.drafts import Response
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import EventLinkState
from app.modules.users.models import User
from tests.factories_calendar_sync import (
    clock,
    draft,
    drain,
    event_links,
    fake,
    linked,
    masters,
    sync,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]


async def _answers(real_db: RealDb, event_id: object) -> list[CalendarEventAttendee]:
    async with real_db.database.session_factory() as session:
        found = await session.scalars(
            select(CalendarEventAttendee).where(CalendarEventAttendee.event_id == event_id)
        )
        return list(found.all())


async def test_her_answer_comes_in_as_her_row_and_goes_out(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    invited = replace(draft("Fremd"), organiser="chef@example.org")
    invited = replace(invited, content=replace(invited.content, own=Response.TENTATIVE))
    rid = fake.add(at.remote, invited, organiser_is_self=False)
    assert (await sync(real_db, fake, at, clock)).outcome == "synced"
    (event,) = await masters(real_db, at.calendar_id)
    (row,) = await _answers(real_db, event.id)
    assert (row.principal_type, row.principal_id, row.email, row.response) == (
        PrincipalType.USER,
        at.user_id,
        None,
        "tentative",
    )
    (known,) = await event_links(real_db, at.link_id)
    assert not known.organiser_is_self and known.state == EventLinkState.SYNCED

    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, at.user_id)
        await InvitationService(session).respond(
            actor, event.id, Response.ACCEPTED, version=event.version
        )
    await drain(real_db)
    (known,) = await event_links(real_db, at.link_id)
    assert known.state == EventLinkState.DIRTY
    assert (await sync(real_db, fake, at, clock)).counts["pushed"] == 1
    sent = fake.live(at.remote)[rid]
    assert sent.content.own is Response.ACCEPTED
    assert [a.email for a in sent.content.attendees] == []  # never her address


async def test_someone_elses_answer_sends_nothing(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    fake.add(at.remote, draft("Meins"))
    await sync(real_db, fake, at, clock)
    (event,) = await masters(real_db, at.calendar_id)
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        assert owner is not None
        actor = await person(session, at.user_id)
        invitee = Invitee(Kind.USER, id=owner.id)
        await InvitationService(session).set_attendees(
            actor, event.id, [invitee], version=event.version
        )
    await drain(real_db)
    await sync(real_db, fake, at, clock)
    (event,) = await masters(real_db, at.calendar_id)
    async with real_db.database.session_factory() as session, session.begin():
        guest = await person(session, owner.id)
        await InvitationService(session).respond(
            guest, event.id, Response.DECLINED, version=event.version
        )
    await drain(real_db)
    (known,) = await event_links(real_db, at.link_id)
    assert known.state == EventLinkState.SYNCED


async def test_an_item_the_provider_could_not_read_is_skipped_never_gone(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    rid = fake.add(at.remote, draft("Lesbar"))
    await sync(real_db, fake, at, clock)
    fake.edit(at.remote, rid, None)  # type: ignore[arg-type]  # unreadable, still there
    fake.expire(at.remote)  # a full read: what it met is not gone
    result = await sync(real_db, fake, at, clock)
    assert result.outcome == "synced"
    assert result.counts["skipped_unreadable_remote"] >= 1
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Lesbar"]
