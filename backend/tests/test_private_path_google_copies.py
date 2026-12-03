"""The private event on the way to a copy target (plan M10 task 16, decision 15, review
R13b-1): a copy goes only to a person who sees the event's content by the lists' rule
(`sight.listed_events_sql` ∧ `full_sql(named=False)`), never by admin power, and an
occurrence she does not see in full goes as an EXDATE of the copy, never with its
content. Every request's body as the Google stub logged it is searched for the secret.

Rounds run on savepoints of the test's connection (`test_private_path_sync._Beside`)."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event
from app.core.principal import Principal, PrincipalType, SystemRole
from app.modules.calendars.attendee_lists import Invitee, Kind
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_writes import Change, Scope
from app.modules.calendars.events import EventService, NewEvent
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sync import marks
from app.modules.calendars.sync.models import CalendarAccount, CalendarEventLink, CalendarLink
from app.modules.calendars.sync.remote_ids import copy_id
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import SECRET, PrivateEvent, actor_of
from tests.factories_calendar_sync import clock
from tests.factories_google import (
    CAL,
    _google_stub,
    _oauth_stub,
    google_egress,
    google_stub,
    oauth_stub,
)
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.test_private_path_google import WEEKLY, _google, _sent, _sync
from tests.test_private_path_sync import _own_calendar

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]


async def _target(
    session: AsyncSession, stub: GoogleStub, user: User, clock: SettableClock
) -> uuid.UUID:
    """Her Google account with a two-way link of her own calendar, its copy target."""
    calendar_id, space_id = await _own_calendar(session, user)
    account_id = await _google(session, stub, user, calendar_id, space_id, clock.now())
    account = await session.get(CalendarAccount, account_id)
    assert account is not None
    account.copy_link_id = await session.scalar(
        select(CalendarLink.id).where(CalendarLink.account_id == account_id)
    )
    await session.flush()
    return account_id


async def test_a_copy_of_a_private_event_goes_only_to_people_who_see_its_content(
    private_event: PrivateEvent,
    session: AsyncSession,
    make_user: MakeUser,
    google_egress: GoogleStub,
    clock: SettableClock,
) -> None:
    p = private_event
    admin = await make_user(SystemRole.ADMIN)
    for who in (p.reader, admin):
        google_egress.state.log.clear()
        account_id = await _target(session, google_egress, who, clock)
        assert (await _sync(session, google_egress, account_id, clock)).outcome == "synced"
        assert google_egress.state.requests("POST") == []
        assert SECRET not in _sent(google_egress)
    links = (await session.execute(select(CalendarEventLink.id))).all()
    assert links == []


async def test_an_occurrence_she_does_not_see_goes_in_her_copy_as_an_exdate_alone(
    private_event: PrivateEvent,
    session: AsyncSession,
    google_egress: GoogleStub,
    clock: SettableClock,
) -> None:
    p = private_event
    organiser = await actor_of(session, p.organiser)
    events, invitations = EventService(session), InvitationService(session)
    series = await events.create(organiser, uuid.UUID(p.calendar["id"]), NewEvent("Reihe", WEEKLY))
    series_id = series.id
    await invitations.set_attendees(
        organiser, series_id, [Invitee(Kind.USER, id=p.outsider.id)], version=series.version
    )
    secret = {"title": f"{SECRET}-Titel", "description": f"{SECRET}-Text", "visibility": "private"}
    version = (await session.get(CalendarEvent, series_id)).version  # type: ignore[union-attr]
    await events.update(
        organiser,
        series_id,
        Change(secret),
        scope=Scope.THIS,
        occurrence="2026-11-30T10:00:00",
        version=version,
    )
    override = await session.scalar(
        select(CalendarEvent).where(CalendarEvent.series_id == series_id)
    )
    assert override is not None
    await invitations.set_attendees(organiser, override.id, [], version=override.version)
    account_id = await _target(session, google_egress, p.outsider, clock)
    assert (await _sync(session, google_egress, account_id, clock)).outcome == "synced"
    rid = copy_id(account_id, series_id, 0)
    held = google_egress.state.calendars[CAL].events
    assert held[rid]["summary"] == "Reihe"
    assert [k for k in held if k.startswith(f"{rid}_")] == []  # no instance written
    assert "EXDATE;TZID=Europe/Berlin:20261130T100000" in held[rid]["recurrence"]
    assert SECRET not in _sent(google_egress)


async def test_a_private_occurrence_copy_goes_only_to_its_invitee_and_leaves_with_her(
    private_event: PrivateEvent,
    session: AsyncSession,
    google_egress: GoogleStub,
    clock: SettableClock,
) -> None:
    """One occurrence she alone is invited to (review R16-12, re-check RC16-5): a
    private override goes to her, who attends it, as a single event; never to a reader
    of the calendar who only sees it busy; taken off it, her copy is withdrawn."""
    p = private_event
    organiser = await actor_of(session, p.organiser)
    events, invitations = EventService(session), InvitationService(session)
    series = await events.create(organiser, uuid.UUID(p.calendar["id"]), NewEvent("Reihe", WEEKLY))
    series_id = series.id
    secret = {"title": f"{SECRET}-Titel", "description": f"{SECRET}-Text", "visibility": "private"}
    await events.update(
        organiser,
        series_id,
        Change(secret),
        scope=Scope.THIS,
        occurrence="2026-11-30T10:00:00",
        version=series.version,
    )
    override = await session.scalar(
        select(CalendarEvent).where(CalendarEvent.series_id == series_id)
    )
    assert override is not None
    override_id = override.id
    await invitations.set_attendees(
        organiser, override_id, [Invitee(Kind.USER, id=p.outsider.id)], version=override.version
    )
    reader = await _target(session, google_egress, p.reader, clock)
    assert (await _sync(session, google_egress, reader, clock)).outcome == "synced"
    assert google_egress.state.requests("POST") == []  # busy for her: no copy
    assert SECRET not in _sent(google_egress)
    google_egress.state.log.clear()
    outsider = await _target(session, google_egress, p.outsider, clock)
    assert (await _sync(session, google_egress, outsider, clock)).outcome == "synced"
    rid = copy_id(outsider, override_id, 0)
    held = google_egress.state.calendars[CAL].events
    assert held[rid]["summary"] == f"{SECRET}-Titel"  # she attends it: in full
    assert not held[rid].get("recurrence")
    row = await session.get(CalendarEvent, override_id)
    assert row is not None
    await invitations.set_attendees(organiser, override_id, [], version=row.version)
    await marks.on_change(session, _updated(p, override_id))
    assert (await _sync(session, google_egress, outsider, clock)).outcome == "synced"
    assert held[rid].get("status") == "cancelled" or rid not in held  # withdrawn
    links = (await session.execute(select(CalendarEventLink.id))).all()
    assert links == []


def _updated(p: PrivateEvent, event_id: uuid.UUID) -> Event:
    return Event(
        id=uuid.uuid4(),
        org_id=p.organiser.org_id,
        type="calendar_event.updated",
        actor=Principal(PrincipalType.USER, p.organiser.id),
        space_id=p.space.id,
        subject_type="calendar_event",
        subject_id=event_id,
        payload={"calendar_id": p.calendar["id"], "fields": ["attendees"]},
        created_at=datetime.now(UTC),
    )
