"""A CalDAV resource is one series with its overrides (plan M10 task 15, RFC 4791 4.1):
written and read through the iCalendar code of task 7a, so what goes out reads back as
the same content (the sync's hash), and `organiser_is_self` comes from ORGANIZER."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from app.modules.calendars.ical.drafts import Content, OverrideDraft
from app.modules.calendars.recurrence import Series
from app.modules.calendars.sync.caldav import resources
from app.modules.calendars.sync.canonical import draft_hash
from tests.factories_calendar_sync import draft

NOW = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)
ME = frozenset({"anna@example.com"})


def series_with_an_exception() -> object:
    moved = OverrideDraft(
        datetime(2026, 11, 30, 10, 0),
        Series(datetime(2026, 11, 30, 14, 0), timedelta(hours=1), "Europe/Berlin", False),
        Content(title="Verschoben"),
    )
    return draft("Planung", rrule="FREQ=WEEKLY;COUNT=4", overrides=(moved,), location="Raum 1")


def test_a_series_with_exceptions_is_one_resource_both_ways() -> None:
    sent = series_with_an_exception()
    body = resources.to_ics(sent, now=NOW)  # type: ignore[arg-type]
    assert body.count(b"BEGIN:VCALENDAR") == 1 and body.count(b"BEGIN:VEVENT") == 2
    read = resources.from_ics(body, zone="Europe/Berlin", addresses=ME)
    assert read is not None
    assert draft_hash(read.draft) == draft_hash(sent)  # type: ignore[arg-type]
    assert [o.content.title for o in read.draft.overrides] == ["Verschoben"]
    assert read.organiser_is_self


def test_organiser_is_self_compares_her_addresses() -> None:
    mine = replace(draft("Meins"), organiser="Anna@Example.com")
    theirs = replace(draft("Fremd"), organiser="ben@example.org")
    for sent, expected in ((mine, True), (theirs, False)):
        read = resources.from_ics(resources.to_ics(sent, now=NOW), zone="UTC", addresses=ME)
        assert read is not None and read.organiser_is_self is expected


def test_a_resource_that_reads_as_no_event_is_unreadable() -> None:
    for body in (b"not a calendar", b"BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n"):
        assert resources.from_ics(body, zone="UTC", addresses=ME) is None
    lone = (
        b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:x\r\n"
        b"RECURRENCE-ID:20261130T100000Z\r\nDTSTART:20261130T140000Z\r\n"
        b"DTEND:20261130T150000Z\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    assert resources.from_ics(lone, zone="UTC", addresses=ME) is None  # an instance alone
