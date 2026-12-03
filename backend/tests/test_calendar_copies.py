"""Mirror copies of invitations in linked calendars (plan M10 task 16, decision 15,
I17), against the Google stub: every person with a copy target gets a copy of the
events she organises or is invited to, only outwards; the copy that comes back is
never an event and never a conflict; deleting it there declines (an invitee) or keeps
it deleted until the event changes (the organiser)."""

import json

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.modules.calendars.attendee_models import Response
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_writes import Scope
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories_calendar_sync import change, clock, conflicts, drain, event_links, masters
from tests.factories_copies import (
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

BASE = "https://herd.example.com"


@pytest.fixture(autouse=True)
def public_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "public_url", BASE)


async def _organiser_and_anna(
    real_db: RealDb, stub: GoogleStub, oauth: OAuthStub, clock: SettableClock
):  # type: ignore[no-untyped-def]
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    at = await google_for(real_db, stub, oauth, clock, anna, "anna@example.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Jour fixe"
    )
    await invite(real_db, event_id, [anna])
    return organiser, anna, at, event_id


async def test_a_recurring_invitation_reaches_every_attendees_linked_calendar(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    anna = await user_id(real_db, real_db.member_email)
    ben, cleo = await new_person(real_db, "ben"), await new_person(real_db, "cleo")
    accounts = [
        await google_for(real_db, google_egress, oauth_stub, clock, who, f"{name}@example.com")
        for who, name in ((organiser, "olga"), (anna, "anna"), (ben, "ben"))
    ]
    event_id = await make_event(
        real_db,
        await local_calendar(real_db, organiser),
        organiser,
        "Jour fixe",
        description="Agenda",
    )
    await invite(real_db, event_id, [anna, ben, cleo], emails=("gast@example.org",))
    await change(
        real_db, event_id, scope=Scope.THIS, occurrence="2026-12-01T10:00:00", title="Spezial"
    )
    rid = CalendarEventLink.remote_id_for(event_id, 0)
    for at in accounts:
        assert (await synced(real_db, google_egress, at, clock)).outcome == "synced"
        copy = masters_in(google_egress, at.remote)[rid]
        assert copy["summary"] == "Jour fixe"
        assert copy["description"] == f"Agenda\n\n{BASE}/calendar?event={event_id}"
        assert not copy.get("attendees")
        assert any(line.startswith("RRULE:FREQ=WEEKLY") for line in copy["recurrence"])  # type: ignore[union-attr]
        exceptions = [e for e in live(google_egress, at.remote).values() if "recurringEventId" in e]
        assert [e["summary"] for e in exceptions] == ["Spezial"]
        assert await masters(real_db, at.calendar_id) == []  # nothing came back as an event
        [held] = await event_links(real_db, at.link_id)
        assert (held.copy, held.state) == (True, EventLinkState.SYNCED)
    sent = json.dumps([r.body for r in google_egress.state.log], ensure_ascii=False)
    assert "gast@example.org" not in sent  # a copy carries no attendees
    assert "real.example.com" not in sent  # the system's people never go as addresses
    assert await response_of(real_db, event_id, cleo) == "needs_action"  # no account: no copy


async def test_copies_go_out_only_and_local_wins(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    _, _, at, event_id = await _organiser_and_anna(real_db, google_egress, oauth_stub, clock)
    rid = CalendarEventLink.remote_id_for(event_id, 0)
    await synced(real_db, google_egress, at, clock)
    await change(real_db, event_id, title="Neuer Titel")
    assert (await synced(real_db, google_egress, at, clock)).counts["pushed"] == 1
    assert masters_in(google_egress, at.remote)[rid]["summary"] == "Neuer Titel"
    assert await conflicts(real_db) == []
    assert await masters(real_db, at.calendar_id) == []


async def test_a_remote_edit_of_a_copy_is_overwritten_and_never_becomes_an_event(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    _, _, at, event_id = await _organiser_and_anna(real_db, google_egress, oauth_stub, clock)
    rid = CalendarEventLink.remote_id_for(event_id, 0)
    await synced(real_db, google_egress, at, clock)
    google_egress.state.edit(at.remote, rid, summary="Dort geändert", location="Woanders")
    result = await synced(real_db, google_egress, at, clock)
    assert (result.counts["copy_overwritten"], result.counts["pushed"]) == (1, 1)
    copy = masters_in(google_egress, at.remote)[rid]
    assert (copy["summary"], copy.get("location") or "") == ("Jour fixe", "")
    assert await masters(real_db, at.calendar_id) == []
    assert await conflicts(real_db) == []


async def test_a_copy_pulled_back_creates_no_event_and_no_conflict(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    _, _, at, event_id = await _organiser_and_anna(real_db, google_egress, oauth_stub, clock)
    first = await synced(real_db, google_egress, at, clock)
    second = await synced(real_db, google_egress, at, clock)
    assert first.counts["pushed"] == 1 and second.counts["copy"] == 1
    assert second.counts["pushed"] == 0 and second.counts["pulled"] == 0
    assert await masters(real_db, at.calendar_id) == []
    assert await conflicts(real_db) == []
    async with real_db.database.session_factory() as session:
        uid = (await session.get(CalendarEvent, event_id)).uid  # type: ignore[union-attr]
        rows = await session.scalar(
            select(func.count()).where(CalendarEvent.uid == uid, CalendarEvent.series_id.is_(None))
        )
    assert rows == 1  # the event shows once: its own row, no mirror of it


async def test_deleting_my_copy_remotely_declines(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser, anna, at, event_id = await _organiser_and_anna(
        real_db, google_egress, oauth_stub, clock
    )
    rid = CalendarEventLink.remote_id_for(event_id, 0)
    await synced(real_db, google_egress, at, clock)
    google_egress.state.remove(at.remote, rid)
    result = await synced(real_db, google_egress, at, clock)
    assert result.counts["copy_declined"] == 1
    assert await response_of(real_db, event_id, anna) == "declined"
    assert await event_links(real_db, at.link_id) == []
    await drain(real_db)
    async with real_db.database.session_factory() as session:
        told = await session.scalar(
            select(Notification.id).where(
                Notification.user_id == organiser,
                Notification.reason == NotificationReason.INVITE_REPLY,
            )
        )
    assert told is not None
    google_egress.state.log.clear()
    await synced(real_db, google_egress, at, clock)
    assert google_egress.state.requests("POST") == []  # declined: no new copy
    assert await response_of(real_db, event_id, anna) == Response.DECLINED


async def test_an_organisers_deleted_copy_stays_deleted_until_the_event_changes(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, organiser, "olga@example.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Plan"
    )
    rid = CalendarEventLink.remote_id_for(event_id, 0)
    await synced(real_db, google_egress, at, clock)
    google_egress.state.remove(at.remote, rid)
    assert (await synced(real_db, google_egress, at, clock)).counts["copy_deleted"] == 1
    google_egress.state.log.clear()
    for _ in range(2):
        await synced(real_db, google_egress, at, clock)
    assert google_egress.state.requests("POST") == []
    assert google_egress.state.requests("PATCH") == []
    assert live(google_egress, at.remote) == {}
    [held] = await event_links(real_db, at.link_id)
    assert held.withdrawn and held.copy


async def test_a_changed_event_recreates_the_deleted_copy_under_a_new_generation(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    organiser = await user_id(real_db, real_db.owner_email)
    at = await google_for(real_db, google_egress, oauth_stub, clock, organiser, "olga@example.com")
    event_id = await make_event(
        real_db, await local_calendar(real_db, organiser), organiser, "Plan"
    )
    await synced(real_db, google_egress, at, clock)
    google_egress.state.remove(at.remote, CalendarEventLink.remote_id_for(event_id, 0))
    await synced(real_db, google_egress, at, clock)
    await change(real_db, event_id, title="Plan B")
    assert (await synced(real_db, google_egress, at, clock)).counts["pushed"] == 1
    again = CalendarEventLink.remote_id_for(event_id, 1)
    assert list(masters_in(google_egress, at.remote)) == [again]
    assert masters_in(google_egress, at.remote)[again]["summary"] == "Plan B"
    [held] = await event_links(real_db, at.link_id)
    assert (held.generation, held.withdrawn, held.state) == (1, False, EventLinkState.SYNCED)
