"""Who writes in a linked calendar (review M10b-A-4, A-5) and what an event answer says
of it (C-1): only the link's person, only while the `two_way` link is `ok`; a copy
target that turns `too_large` or `gone` is cleared; `EventOut.held` names why an event
takes only `busy` here, in full sight alone."""

import uuid

import pytest
from sqlalchemy import select, update

from app.core.errors import Conflict
from app.modules.audit.models import AuditLog
from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.event_schemas import EventOut
from app.modules.calendars.event_writes import Change, Scope
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sight import Sight
from app.modules.calendars.sync.copy_target import set_copy_target
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import CalendarAccount, CalendarLink, LinkStatus
from app.modules.calendars.sync.provider import CalendarGone
from app.modules.calendars.sync.withdrawal import TARGET_SET
from tests.factories_calendar_sync import (
    Linked,
    account_of,
    clock,
    draft,
    fake,
    linked,
    masters,
    sync,
)
from tests.factories_copies import SINGLE, user_id
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.fake_calendar_provider import FakeCalendarProvider

__all__ = ["clock", "fake"]  # fixtures


async def _event(
    real_db: RealDb,
    fake: FakeCalendarProvider,
    at: Linked,
    clock: SettableClock,
    *,
    organiser_is_self: bool = True,
) -> uuid.UUID:
    fake.add(at.remote, draft("Dort"), organiser_is_self=organiser_is_self)
    await sync(real_db, fake, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    return event.id


async def _refusal(real_db: RealDb, who: uuid.UUID, event_id: uuid.UUID, write: str) -> Conflict:
    async with real_db.database.session_factory() as session, session.begin():
        actor = await person(session, who)
        events = EventService(session)
        version = (await events.get(actor, event_id)).event.version
        with pytest.raises(Conflict) as refused:
            if write == "update":
                await events.update(
                    actor,
                    event_id,
                    Change({"title": "Anders"}),
                    scope=Scope.ALL,
                    occurrence=None,
                    version=version,
                )
            elif write == "delete":
                await events.delete(
                    actor, event_id, scope=Scope.ALL, occurrence=None, version=version
                )
            else:
                await InvitationService(session).set_attendees(
                    actor,
                    event_id,
                    [Invitee(Kind.EMAIL, email="gast@example.org")],
                    version=version,
                )
        return refused.value


async def test_only_the_links_person_writes_in_her_linked_calendar(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    event_id = await _event(real_db, fake, at, clock)
    admin = await user_id(real_db, real_db.owner_email)
    for write in ("update", "delete", "attendees"):
        refused = await _refusal(real_db, admin, event_id, write)
        assert (refused.code, refused.details) == (
            "calendar.read_only",
            {"reason": "linked_elsewhere"},
        )
    async with real_db.database.session_factory() as session, session.begin():
        as_admin = await person(session, admin)
        with pytest.raises(Conflict) as made:
            await EventService(session).create(as_admin, at.calendar_id, NewEvent("Neu", SINGLE))
        assert made.value.details == {"reason": "linked_elsewhere"}
        her = await person(session, at.user_id)
        await EventService(session).create(her, at.calendar_id, NewEvent("Ihrer", SINGLE))


async def test_a_link_too_large_or_gone_takes_no_writes(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    event_id = await _event(real_db, fake, at, clock)
    for state in (LinkStatus.TOO_LARGE, LinkStatus.GONE):
        async with real_db.database.session_factory() as session, session.begin():
            await session.execute(
                update(CalendarLink).where(CalendarLink.id == at.link_id).values(state=state)
            )
        refused = await _refusal(real_db, at.user_id, event_id, "update")
        assert (refused.code, refused.details) == ("calendar.read_only", {"link_state": state})


async def test_a_copy_target_must_be_ok_and_is_cleared_when_it_goes(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    async with real_db.database.session_factory() as session, session.begin():
        await session.execute(
            update(CalendarLink)
            .where(CalendarLink.id == at.link_id)
            .values(state=LinkStatus.TOO_LARGE)
        )
    account = await account_of(real_db, at.account_id)
    async with real_db.database.session_factory() as session, session.begin():
        with pytest.raises(Conflict) as refused:
            await set_copy_target(
                session,
                await person(session, at.user_id),
                at.account_id,
                at.link_id,
                version=account.version,
                clock=clock,
            )
        assert (refused.value.code, refused.value.details) == (
            "calendar_sync.copy_target_unavailable",
            {"link_state": "too_large"},
        )
        await session.execute(
            update(CalendarLink).where(CalendarLink.id == at.link_id).values(state=LinkStatus.OK)
        )
        await session.execute(
            update(CalendarAccount)
            .where(CalendarAccount.id == at.account_id)
            .values(copy_link_id=at.link_id)
        )
    fake.fail("changes", CalendarGone())
    await sync(real_db, fake, at, clock)
    assert (await account_of(real_db, at.account_id)).copy_link_id is None
    async with real_db.database.session_factory() as session:
        entries = (
            await session.scalars(select(AuditLog).where(AuditLog.action == TARGET_SET))
        ).all()
    assert [e.details for e in entries] == [{"link_id": None, "reason": "gone"}]


async def test_held_is_named_in_full_sight_only(
    real_db: RealDb, fake: FakeCalendarProvider, clock: SettableClock
) -> None:
    at = await linked(real_db, fake, clock)
    event_id = await _event(real_db, fake, at, clock, organiser_is_self=False)
    async with real_db.database.session_factory() as session:
        her = await person(session, at.user_id)
        events = EventService(session)
        seen = await events.get(her, event_id)
        held = await events.held(her, seen.event, seen.sight)
        assert held == "event.organised_elsewhere"
        assert EventOut.of(seen.event, seen.sight, held).held == "event.organised_elsewhere"
        assert await events.held(her, seen.event, Sight.BUSY) is None
        assert EventOut.of(seen.event, Sight.BUSY, held).held is None
