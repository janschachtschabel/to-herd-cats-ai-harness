"""Reading Google after the task 14 review: a lossy read makes the event read-only
here but for `busy` (R14-3, R14-7), exceptions beyond a read and a calendar list
beyond its pages are counted (R14-13), a read stays within its requests (R14-11) and
a lone instance is counted as an event of its own (R14-9)."""

import pytest

from app.core.errors import AppError
from app.core.metrics import REGISTRY
from app.modules.calendars.sync.google import client as google_client
from app.modules.calendars.sync.google import groups
from app.modules.calendars.sync.google import provider as google_provider
from app.modules.calendars.sync.google.provider import LIST_CUT
from tests.factories_calendar_sync import change, clock, event_links, masters
from tests.factories_google import (
    CAL,
    _google_stub,
    _oauth_stub,
    access_for,
    google_egress,
    google_linked,
    google_stub,
    oauth_stub,
    provider_for,
    state_of,
)
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub
from tests.test_google_provider_writes import sync_with

__all__ = ["_google_stub", "_oauth_stub", "clock", "google_egress", "google_stub", "oauth_stub"]

ZONE = "Europe/Berlin"
TIMES = {
    "start": {"dateTime": "2026-12-03T10:00:00+01:00", "timeZone": ZONE},
    "end": {"dateTime": "2026-12-03T11:00:00+01:00", "timeZone": ZONE},
}
GUESTS = [{"email": f"gast{n:03d}@example.org", "responseStatus": "accepted"} for n in range(120)]


def _weekly(stub: GoogleStub, master: str, moved: int) -> None:
    stub.state.add(CAL, {"id": master, "summary": "Serie", "recurrence": ["RRULE:FREQ=WEEKLY"]})
    stub.state.edit(CAL, master, **TIMES)
    for day in range(10, 10 + 7 * moved, 7):
        stub.state.add(
            CAL,
            {
                "id": f"{master}_202612{day:02d}T090000Z",
                "recurringEventId": master,
                "iCalUID": f"{master}@google.com",
                "originalStartTime": {"dateTime": f"2026-12-{day:02d}T10:00:00+01:00"},
                "start": {"dateTime": f"2026-12-{day:02d}T12:00:00+01:00", "timeZone": ZONE},
                "end": {"dateTime": f"2026-12-{day:02d}T13:00:00+01:00", "timeZone": ZONE},
                "summary": f"Verschoben {day}",
            },
        )


async def test_a_lossy_event_takes_only_busy_here_and_google_keeps_what_was_cut(
    real_db: RealDb, google_egress: GoogleStub, oauth_stub: OAuthStub, clock: SettableClock
) -> None:
    at = await google_linked(real_db, google_egress, oauth_stub, clock)
    state = google_egress.state
    state.add(CAL, {"id": "vielegaeste1", "summary": "Gross", "attendees": GUESTS, **TIMES})
    provider = provider_for(google_egress)
    await sync_with(real_db, provider, at, clock)
    [event] = await masters(real_db, at.calendar_id)
    [link] = await event_links(real_db, at.link_id)
    assert link.lossy and link.organiser_is_self
    with pytest.raises(AppError) as refused:
        await change(real_db, event.id, location="Raum 2")
    assert (refused.value.status_code, refused.value.code) == (409, "calendar_sync.lossy_read")
    await change(real_db, event.id, busy=False)
    await sync_with(real_db, provider, at, clock)
    held = state.calendars[CAL].events["vielegaeste1"]
    assert held["transparency"] == "transparent" and len(held["attendees"]) == 120
    (patched,) = state.requests("PATCH")
    assert patched.body == {"transparency": "transparent"}
    assert patched.query["sendUpdates"] == "none"  # nothing an attendee hears of
    state.edit(CAL, "vielegaeste1", attendees=GUESTS[:3])  # read whole again
    await sync_with(real_db, provider, at, clock)
    [link] = await event_links(real_db, at.link_id)
    assert not link.lossy
    await change(real_db, event.id, location="Raum 2")


async def test_exceptions_beyond_a_read_are_counted_and_the_series_is_lossy(
    google_egress: GoogleStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(groups, "GROUP_PAGE_SIZE", 2)
    monkeypatch.setattr(groups, "GROUP_PAGES", 1)
    google_egress.state.calendar(CAL)
    _weekly(google_egress, "langeserie1", moved=3)
    provider, access = provider_for(google_egress), access_for(google_egress)
    changes = await provider.changes(access, state_of(), None)
    (item,) = changes.items
    assert changes.counts == {groups.EXCEPTIONS_CUT: 1}
    assert item.lossy and item.draft is not None and len(item.draft.overrides) < 3


async def test_a_page_of_series_stays_within_the_requests_of_one_call(
    google_egress: GoogleStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    google_egress.state.calendar(CAL)
    masters_ = [f"serie{n:04d}" for n in range(groups.PAGE_SIZE + 5)]
    for master in masters_:
        _weekly(google_egress, master, moved=2)
    provider, access = provider_for(google_egress, page_size=500), access_for(google_egress)
    page = await provider.changes(access, state_of(), None)
    while page.next_page is not None:
        page = await provider.changes(access, state_of(), page.next_page)
    token = page.next_token
    for master in masters_:  # only the masters change: each page lists series alone
        google_egress.state.edit(CAL, master, summary="Neu")
    monkeypatch.setattr(groups, "GROUP_PAGE_SIZE", 1)  # every series wants three pages
    before = len(google_egress.state.requests())
    changes = await provider.changes(access, state_of(token=token), None)
    asked = len(google_egress.state.requests()) - before
    assert len(changes.items) == groups.PAGE_SIZE and asked == google_client.MAX_REQUESTS
    assert changes.next_page is not None
    assert 0 < changes.counts[groups.EXCEPTIONS_CUT] < groups.PAGE_SIZE


async def test_a_lone_instance_is_counted_as_an_event_of_its_own(
    google_egress: GoogleStub,
) -> None:
    state = google_egress.state
    state.calendar(CAL)
    state.add(
        CAL,
        {
            "id": "fremdeserie01_20261203T090000Z",
            "recurringEventId": "fremdeserie01",
            "originalStartTime": {"dateTime": "2026-12-03T10:00:00+01:00"},
            "summary": "Einmal",
            "organizer": {"email": "chef@example.org"},
            **TIMES,
        },
    )
    provider, access = provider_for(google_egress), access_for(google_egress)
    changes = await provider.changes(access, state_of(), None)
    (item,) = changes.items
    assert item.remote_id == "fremdeserie01_20261203T090000Z" and not item.organiser_is_self
    assert changes.counts == {groups.LONE_INSTANCE: 1}
    state.remove(CAL, "fremdeserie01_20261203T090000Z")  # uninvited from it
    (gone,) = (await provider.changes(access, state_of(token=changes.next_token), None)).items
    assert gone.deleted and gone.remote_id == "fremdeserie01_20261203T090000Z"


async def test_a_calendar_list_beyond_its_pages_is_counted(
    google_egress: GoogleStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(google_provider, "LIST_PAGES", 1)
    monkeypatch.setattr(google_provider, "LIST_PAGE_SIZE", 1)
    google_egress.state.calendar(CAL)
    google_egress.state.calendar("zweiter@example.com")
    kind = {"kind": LIST_CUT}
    before = REGISTRY.get_sample_value("herd_calendar_sync_events_total", kind) or 0.0
    found = await provider_for(google_egress).calendars(access_for(google_egress))
    assert [c.remote_id for c in found] == [CAL]
    assert REGISTRY.get_sample_value("herd_calendar_sync_events_total", kind) == before + 1
