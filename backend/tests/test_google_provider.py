"""The Google provider against the stub, reading (plan M10 task 14): pages and tokens,
the 410, a series with its exceptions as one remote object, an event organised
elsewhere. Writing: `test_google_provider_writes.py`; the access, the guard and the
preset: `test_google_access.py`."""

from datetime import UTC, datetime

import pytest

from app.modules.calendars.ical.drafts import Response
from app.modules.calendars.sync.google import ids
from app.modules.calendars.sync.provider import TokenExpired
from tests.factories_google import (
    CAL,
    _google_stub,
    _oauth_stub,
    access_for,
    google_egress,
    google_stub,
    oauth_stub,
    provider_for,
    state_of,
)
from tests.support.google_calendar_stub import GoogleStub

__all__ = ["_google_stub", "_oauth_stub", "google_egress", "google_stub", "oauth_stub"]

ZONE = "Europe/Berlin"


def single(event_id: str, title: str, day: int = 3) -> dict[str, object]:
    return {
        "id": event_id,
        "summary": title,
        "start": {"dateTime": f"2026-12-{day:02d}T10:00:00+01:00", "timeZone": ZONE},
        "end": {"dateTime": f"2026-12-{day:02d}T11:00:00+01:00", "timeZone": ZONE},
    }


def weekly(event_id: str) -> dict[str, object]:
    return single(event_id, "Jour fixe", day=1) | {"recurrence": ["RRULE:FREQ=WEEKLY"]}


def cancelled_instance(master: str, day: int) -> dict[str, object]:
    at = datetime(2026, 12, day, 9, tzinfo=UTC)
    return {
        "id": ids.instance_id(master, at),
        "status": "cancelled",
        "recurringEventId": master,
        "originalStartTime": {"dateTime": f"2026-12-{day:02d}T10:00:00+01:00", "timeZone": ZONE},
    }


async def test_incremental_sync_pages_and_keeps_the_token(google_egress: GoogleStub) -> None:
    state = google_egress.state
    state.calendar(CAL)
    for n in range(3):
        state.add(CAL, single(f"evt0{n}aa", f"Termin {n}"))
    provider, access = provider_for(google_egress, page_size=2), access_for(google_egress)
    first = await provider.changes(access, state_of(), None)
    assert [i.remote_id for i in first.items] == ["evt00aa", "evt01aa"]
    assert first.next_page is not None and first.next_token is None
    second = await provider.changes(access, state_of(), first.next_page)
    assert [i.remote_id for i in second.items] == ["evt02aa"]
    assert second.next_page is None and second.next_token is not None
    assert second.items[0].draft is not None and second.items[0].draft.content.title == "Termin 2"

    state.edit(CAL, "evt01aa", summary="Geändert")
    state.remove(CAL, "evt02aa")
    changed = await provider.changes(access, state_of(token=second.next_token), None)
    by_id = {i.remote_id: i for i in changed.items}
    assert set(by_id) == {"evt01aa", "evt02aa"}
    assert by_id["evt02aa"].deleted and by_id["evt02aa"].draft is None
    assert by_id["evt01aa"].draft is not None
    assert by_id["evt01aa"].draft.content.title == "Geändert"
    assert changed.next_token not in (None, second.next_token)
    listed = state.requests("GET")
    assert listed[1].query["pageToken"] == first.next_page
    assert listed[2].query["syncToken"] == second.next_token
    assert all("iCalUID" not in r.query for r in listed)  # single events: no further read
    assert all(r.query.get("singleEvents") in (None, "false") for r in listed)


async def test_410_starts_a_full_read(google_egress: GoogleStub) -> None:
    state = google_egress.state
    state.calendar(CAL)
    state.add(CAL, single("evt00aa", "Termin"))
    provider, access = provider_for(google_egress), access_for(google_egress)
    token = (await provider.changes(access, state_of(), None)).next_token
    state.expire(CAL)
    with pytest.raises(TokenExpired):
        await provider.changes(access, state_of(token=token), None)
    again = await provider.changes(access, state_of(), None)
    assert [i.remote_id for i in again.items] == ["evt00aa"]


async def test_a_cancelled_instance_becomes_an_exdate(google_egress: GoogleStub) -> None:
    state = google_egress.state
    state.calendar(CAL)
    master = state.add(CAL, weekly("serie0001"))
    provider, access = provider_for(google_egress), access_for(google_egress)
    token = (await provider.changes(access, state_of(), None)).next_token
    gone = cancelled_instance(master, 8)
    state.add(CAL, gone | {"iCalUID": f"{master}@google.com"})
    changed = await provider.changes(access, state_of(token=token), None)
    (item,) = changed.items  # the series, never the instance alone
    assert item.remote_id == master and item.draft is not None
    assert item.draft.series.exdates == (datetime(2026, 12, 8, 10),)
    full = await provider.changes(access, state_of(), None)
    assert [(i.remote_id, i.etag) for i in full.items] == [(master, item.etag)]


async def test_an_event_i_do_not_organise_is_read_only_here(google_egress: GoogleStub) -> None:
    state = google_egress.state
    state.calendar(CAL)
    invited = single("fremd0001", "Fremd") | {
        "organizer": {"email": "chef@example.org"},
        "attendees": [
            {"email": "chef@example.org", "organizer": True, "responseStatus": "accepted"},
            {"email": CAL, "self": True, "responseStatus": "needsAction"},
        ],
    }
    state.add(CAL, invited)
    provider, access = provider_for(google_egress), access_for(google_egress)
    (item,) = (await provider.changes(access, state_of(), None)).items
    assert not item.organiser_is_self and item.draft is not None
    assert item.draft.content.own is Response.NEEDS_ACTION
    assert item.draft.organiser == "chef@example.org"


async def test_the_calendars_and_the_account_are_named(google_egress: GoogleStub) -> None:
    state = google_egress.state
    state.calendar(CAL, "Anna")
    state.calendar("team@group.calendar.google.com", "Team", access_role="reader")
    state.calendar("frei@group.calendar.google.com", "Frei", access_role="freeBusyReader")
    provider, access = provider_for(google_egress), access_for(google_egress)
    found = await provider.calendars(access)
    assert [(c.remote_id, c.name, c.writable, c.time_zone) for c in found] == [
        (CAL, "Anna", True, ZONE),
        ("team@group.calendar.google.com", "Team", False, ZONE),
    ]
    assert await provider.identity(access) == state.subject
    path = state.requests("GET")[-1].path
    assert path.endswith("/users/me/calendarList/primary")
