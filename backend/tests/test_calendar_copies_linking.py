"""Mirror copies (plan M10 task 16, decision 15): no copy of an event already in that
account, a remote event with a known UID linked instead of made twice, a copy removed
once its person declines or loses sight of the event, and invitations to addresses
delivered only through a two-way linked Google calendar (decision 7)."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select

from app.core.outbox import EventOutbox
from app.core.pagination import PageParams
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_writes import UPDATED
from app.modules.calendars.invitation_schemas import AttendeeOut
from app.modules.calendars.invitations import InvitationService
from app.modules.calendars.sync.copy_target import set_copy_target
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import (
    AccountState,
    CalendarAccount,
    CalendarEventLink,
    LinkMode,
)
from app.modules.calendars.sync.remote_ids import copy_id
from tests.factories_calendar_sync import clock, event_links, linked, masters
from tests.factories_copies import (
    SINGLE,
    answer,
    google_for,
    invite,
    live,
    local_calendar,
    make_event,
    masters_in,
    new_person,
    response_of,
    synced,
    user_id,
)
from tests.factories_google import _google_stub, _oauth_stub, google_egress, google_stub, oauth_stub
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]


async def test_no_copy_for_an_event_already_in_that_account(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    olga = await google_for(real_db, google_egress, oauth_stub, clock, organiser, "olga@x.com")
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(real_db, olga.calendar_id, organiser, "In Google", SINGLE)
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, olga, clock)
    [own] = await event_links(real_db, olga.link_id)
    assert (own.event_id, own.copy) == (event_id, False)  # the event itself, no copy of it
    assert list(live(google_egress, olga.remote)) == [CalendarEventLink.remote_id_for(event_id, 0)]
    await synced(real_db, google_egress, at, clock)
    [copy] = await event_links(real_db, at.link_id)
    assert (copy.event_id, copy.copy) == (event_id, True)  # another account: a copy


async def test_a_remote_event_with_a_known_uid_links_instead_of_duplicating(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Treffen", SINGLE
    )
    await invite(real_db, event_id, [anna])
    async with real_db.database.session_factory() as session:
        uid = (await session.get(CalendarEvent, event_id)).uid  # type: ignore[union-attr]
    google_egress.state.add(
        at.remote,
        {
            "id": "invitationfromelsewhere",
            "iCalUID": uid,
            "summary": "Treffen",
            "organizer": {"email": "olga@extern.example"},
            "start": {"dateTime": "2026-11-25T14:00:00+01:00"},
            "end": {"dateTime": "2026-11-25T15:00:00+01:00"},
        },
    )
    result = await synced(real_db, google_egress, at, clock)
    assert result.counts["linked"] == 1
    assert await masters(real_db, at.calendar_id) == []  # no second event
    [held] = await event_links(real_db, at.link_id)
    assert (held.event_id, held.remote_id, held.copy) == (event_id, "invitationfromelsewhere", True)
    assert not held.organiser_is_self
    assert google_egress.state.requests("POST") == []  # no copy of ours beside it
    assert list(live(google_egress, at.remote)) == ["invitationfromelsewhere"]
    google_egress.state.log.clear()
    await synced(real_db, google_egress, at, clock)
    assert [r.method for r in google_egress.state.log if r.method != "GET"] == []
    google_egress.state.remove(at.remote, "invitationfromelsewhere")  # not ours: no decline
    assert (await synced(real_db, google_egress, at, clock)).counts["copy_declined"] == 0
    assert await response_of(real_db, event_id, anna) == Response.NEEDS_ACTION
    [held] = await event_links(real_db, at.link_id)  # still invited: now a copy of ours
    assert (held.event_id, held.copy_ours) == (event_id, True)


async def test_declining_or_losing_sight_removes_my_copy(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    ben = await new_person(real_db, "ben")
    for_anna = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    for_ben = await google_for(real_db, google_egress, oauth_stub, clock, ben, "ben@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    await invite(real_db, event_id, [anna, ben])
    for at in (for_anna, for_ben):  # each account's copy under an id of its own (M10b-B-1)
        await synced(real_db, google_egress, at, clock)
        assert copy_id(at.account_id, event_id, 0) in masters_in(google_egress, at.remote)
    await answer(real_db, event_id, anna, Response.DECLINED)
    assert (await synced(real_db, google_egress, for_anna, clock)).counts["copy_withdrawn"] == 1
    assert masters_in(google_egress, for_anna.remote) == {}
    assert await event_links(real_db, for_anna.link_id) == []
    await invite(real_db, event_id, [anna])  # ben is taken off
    await synced(real_db, google_egress, for_ben, clock)
    assert masters_in(google_egress, for_ben.remote) == {}
    assert await event_links(real_db, for_ben.link_id) == []


async def _deliveries(real_db: RealDb, event_id: uuid.UUID) -> list[str]:
    async with real_db.database.session_factory() as session:
        event = await session.get(CalendarEvent, event_id)
        assert event is not None
        actor = await person(session, event.organizer_id)
        listed = await InvitationService(session).attendees(actor, event_id, PageParams())
        return [
            AttendeeOut.listed(row, by_link=listed.by_link).delivery for row in listed.page.items
        ]


async def _updates(real_db: RealDb, event_id: uuid.UUID) -> int:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            select(func.count())
            .select_from(EventOutbox)
            .where(EventOutbox.subject_id == event_id, EventOutbox.type == UPDATED)
        )
        return int(found or 0)


async def test_external_delivery_is_provider_only_in_a_two_way_linked_google_calendar(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    google = await google_for(real_db, google_egress, oauth_stub, clock, organiser, "olga@x.com")
    caldav = await linked(real_db, None, clock, email=real_db.owner_email)
    local = await local_calendar(real_db, organiser)
    made = {}
    for calendar_id in (google.calendar_id, caldav.calendar_id, local):
        made[calendar_id] = await make_event(real_db, calendar_id, organiser, "Mit Gast", SINGLE)
        await invite(real_db, made[calendar_id], [anna], emails=("gast@example.org",))
    # not yet sent (review R16-11): the provider has told nobody, it will (M10b-C-2)
    assert sorted(await _deliveries(real_db, made[google.calendar_id])) == [
        "internal",
        "pending",
    ]
    before = await _updates(real_db, made[google.calendar_id])
    await synced(real_db, google_egress, google, clock)
    assert await _updates(real_db, made[google.calendar_id]) == before + 1  # read again
    expected = {google.calendar_id: "provider", caldav.calendar_id: "not_sent", local: "not_sent"}
    for calendar_id, delivery in expected.items():
        assert sorted(await _deliveries(real_db, made[calendar_id])) == sorted(
            ["internal", delivery]
        )
    for state in (AccountState.PAUSED, AccountState.NEEDS_RECONNECT, AccountState.FAILING):
        async with real_db.database.session_factory() as session, session.begin():
            account = await session.get(CalendarAccount, google.account_id)
            assert account is not None
            account.state = state  # it sends nothing now
        deliveries = await _deliveries(real_db, made[google.calendar_id])
        assert sorted(deliveries) == ["internal", "not_sent"]


async def test_a_read_only_link_delivers_nothing(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    anna = await user_id(real_db, real_db.member_email)
    reading = await google_for(
        real_db, google_egress, oauth_stub, clock, anna, "anna@x.com", mode=LinkMode.READ_ONLY
    )
    google_egress.state.add(
        reading.remote,
        {
            "id": "gelesen",
            "summary": "Gelesen",
            "start": {"dateTime": "2026-11-25T14:00:00+01:00"},
            "end": {"dateTime": "2026-11-25T15:00:00+01:00"},
            "organizer": {"email": "anna@x.com", "self": True},
            "attendees": [{"email": "gast@example.org"}],
        },
    )
    await synced(real_db, google_egress, reading, clock)
    (event,) = await masters(real_db, reading.calendar_id)
    assert await _deliveries(real_db, event.id) == ["not_sent"]


async def test_an_invitation_brings_the_invitees_copying_account_forward(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    later = datetime(2100, 1, 1, tzinfo=UTC)
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        account.next_sync_at = later
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    assert await _due_at(real_db, at.account_id) == later  # not hers yet
    await invite(real_db, event_id, [anna])
    assert await _due_at(real_db, at.account_id) < later  # a copy may be due


async def _due_at(real_db: RealDb, account_id: uuid.UUID) -> datetime:
    async with real_db.database.session_factory() as session:
        account = await session.get(CalendarAccount, account_id)
        assert account is not None
        return account.next_sync_at


async def test_letting_the_copy_target_go_deletes_its_copies_remotely(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, anna, "anna@x.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Runde", SINGLE
    )
    await invite(real_db, event_id, [anna])
    await synced(real_db, google_egress, at, clock)
    assert copy_id(at.account_id, event_id, 0) in masters_in(google_egress, at.remote)
    async with real_db.database.session_factory() as session, session.begin():
        account = await session.get(CalendarAccount, at.account_id)
        assert account is not None
        actor = await person(session, anna)
        await set_copy_target(
            session, actor, at.account_id, None, version=account.version, clock=clock
        )
    assert (await synced(real_db, google_egress, at, clock)).counts["copy_withdrawn"] == 1
    assert masters_in(google_egress, at.remote) == {}
    assert await event_links(real_db, at.link_id) == []
