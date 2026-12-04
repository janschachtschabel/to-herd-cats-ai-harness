"""Sending to Google after the task 14 review: a put goes on in parts within its
requests (R14-1, R14-11), an event cancelled here is made anew when it takes place
again (R14-2), an occurrence Google lacks keeps the link unsynced (R14-13), a gone
calendar stops its link alone (R14-10)."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.modules.calendars.event_writes import Scope
from app.modules.calendars.sync.google import client as google_client
from app.modules.calendars.sync.models import (
    AccountState,
    CalendarEventLink,
    EventLinkState,
    LinkStatus,
)
from app.modules.messaging.notification_models import Notification, NotificationReason
from tests.factories_calendar_sync import (
    account_of,
    change,
    clock,
    conflicts,
    event_links,
    link_of,
    make,
    masters,
)
from tests.factories_google import (
    CAL,
    _google_stub,
    _oauth_stub,
    google_egress,
    google_linked,
    google_stub,
    oauth_stub,
    provider_for,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub
from tests.test_google_provider_writes import sync_with

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]

WEEKS = [f"2026-12-{day:02d}T10:00:00" for day in (1, 8, 15, 22, 29)] + ["2027-01-05T10:00:00"]


def _exceptions(stub: GoogleStub) -> dict[str, str]:
    held = stub.state.calendars[CAL].events.values()
    return {e["id"]: e.get("summary", "") for e in held if "recurringEventId" in e}


async def test_a_put_beyond_its_requests_goes_on_in_parts_and_makes_no_conflict(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(google_client, "MAX_REQUESTS", 6)
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    provider = provider_for(google_egress)
    event_id = await make(real_db, at, "Jour fixe", rrule="FREQ=WEEKLY")
    assert (await sync_with(real_db, provider, at, clock)).counts["pushed"] == 1
    for n, week in enumerate(WEEKS):
        await change(real_db, event_id, scope=Scope.THIS, occurrence=week, title=f"Woche {n}")
    first = await sync_with(real_db, provider, at, clock)
    assert (first.outcome, first.counts["pushed_in_part"]) == ("synced", 1)
    [link] = await event_links(real_db, at.link_id)
    assert link.partial and link.state == EventLinkState.DIRTY
    assert (await account_of(real_db, at.account_id)).next_sync_at == clock.now()  # at once
    assert len(_exceptions(google_egress)) == 3  # GET, list, master, three instances
    second = await sync_with(real_db, provider, at, clock)
    assert (second.outcome, second.counts["pushed"]) == ("synced", 1)
    assert sorted(_exceptions(google_egress).values()) == [f"Woche {n}" for n in range(6)]
    [link] = await event_links(real_db, at.link_id)
    assert not link.partial and link.state == EventLinkState.SYNCED
    clock.advance(timedelta(minutes=10))
    patches = len(google_egress.state.requests("PATCH"))
    assert (await sync_with(real_db, provider, at, clock)).outcome == "synced"
    assert len(google_egress.state.requests("PATCH")) == patches  # nothing sent again
    assert await conflicts(real_db) == []


async def test_an_event_taking_place_again_is_made_anew_under_the_next_id(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    provider = provider_for(google_egress)
    event_id = await make(real_db, at, "Wackelig")
    await sync_with(real_db, provider, at, clock)
    first = CalendarEventLink.remote_id_for(event_id, 0)
    await change(real_db, event_id, status="cancelled")
    await sync_with(real_db, provider, at, clock)
    held = google_egress.state.calendars[CAL].events
    assert held[first]["status"] == "cancelled"
    [link] = await event_links(real_db, at.link_id)
    assert link.withdrawn and link.etag is None and link.state == EventLinkState.SYNCED
    await sync_with(real_db, provider, at, clock)  # Google's tombstone: no deletion here
    await change(real_db, event_id, status="confirmed")
    await sync_with(real_db, provider, at, clock)
    again = CalendarEventLink.remote_id_for(event_id, 1)
    assert held[again]["status"] == "confirmed" and held[again]["summary"] == "Wackelig"
    [link] = await event_links(real_db, at.link_id)
    assert (link.remote_id, link.generation, link.withdrawn) == (again, 1, False)
    assert [(e.id, e.status) for e in await masters(real_db, at.calendar_id)] == [
        (event_id, "confirmed")
    ]
    assert await conflicts(real_db) == []


async def test_an_event_cancelled_before_it_was_sent_is_never_sent(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    event_id = await make(real_db, at, "Gleich abgesagt")
    await change(real_db, event_id, status="cancelled")
    assert (await sync_with(real_db, provider_for(google_egress), at, clock)).outcome == "synced"
    assert google_egress.state.requests("POST") == []
    [link] = await event_links(real_db, at.link_id)
    assert link.withdrawn and link.state == EventLinkState.SYNCED


async def test_an_occurrence_google_lacks_keeps_the_link_unsynced_and_is_counted(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    provider = provider_for(google_egress)
    event_id = await make(real_db, at, "Serie", rrule="FREQ=WEEKLY")
    await change(real_db, event_id, scope=Scope.THIS, occurrence=WEEKS[0], title="Anders")
    google_egress.state.fail(404, "notFound", method="PATCH")  # the instance's patch
    first = await sync_with(real_db, provider, at, clock)
    assert first.counts["calendar_sync.instance_missing"] == 1
    [link] = await event_links(real_db, at.link_id)
    assert link.partial and link.state == EventLinkState.DIRTY
    clock.advance(timedelta(minutes=10))
    await sync_with(real_db, provider, at, clock)
    [link] = await event_links(real_db, at.link_id)
    assert not link.partial and link.state == EventLinkState.SYNCED
    assert list(_exceptions(google_egress).values()) == ["Anders"]
    assert await conflicts(real_db) == []


async def test_a_calendar_gone_at_google_stops_its_link_alone_and_tells_her(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    provider = provider_for(google_egress)
    await make(real_db, at, "Bleibt hier")
    await sync_with(real_db, provider, at, clock)
    del google_egress.state.calendars[CAL]
    result = await sync_with(real_db, provider, at, clock)
    assert (result.outcome, result.counts["calendar_sync.calendar_gone"]) == ("synced", 1)
    assert (await link_of(real_db, at.link_id)).state == LinkStatus.GONE
    account = await account_of(real_db, at.account_id)
    assert (account.state, account.failures) == (AccountState.ACTIVE, 0)
    assert [e.title for e in await masters(real_db, at.calendar_id)] == ["Bleibt hier"]
    async with real_db.database.session_factory() as session:
        told = await session.scalar(
            select(Notification.calendar_account_id).where(
                Notification.user_id == at.user_id,
                Notification.reason == NotificationReason.CALENDAR_SYNC,
            )
        )
    assert told == at.account_id
    asked = len(google_egress.state.requests())
    await sync_with(real_db, provider, at, clock)  # no longer read
    assert [r.path for r in google_egress.state.requests()[asked:]] == [
        "/calendar/v3/users/me/calendarList/primary"
    ]
