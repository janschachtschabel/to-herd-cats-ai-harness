"""A subscription's file in its calendar (plan M10 task 8b): written through the import
path as the system, the calendar read-only for everyone, the file mirrored (what it
no longer holds is deleted, what was left out kept), and an answer that is no
calendar changes nothing; a first empty answer neither."""

from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.core.principal import SYSTEM_ID, PrincipalType
from app.modules.audit.models import AuditLog
from app.modules.calendars import importing
from app.modules.calendars.attendee_models import CalendarEventAttendee
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.calendars.subscription_fetch import FetchFailed
from app.modules.messaging.notification_models import Notification
from tests.factories_calendar import window
from tests.factories_ical import ics, import_file, vevent
from tests.factories_invitations import person, put_attendees
from tests.factories_reminders import clock, fire_due, remind, reminded
from tests.factories_subscriptions_api import Moderated, live_rows, mirrored, subscribe
from tests.support.clock import SettableClock
from tests.test_event_writes import delete, patch

__all__ = ["clock"]

NOV = ("2026-11-16T00:00:00Z", "2026-12-31T00:00:00Z")
WEEKLY = vevent(
    "jour@example.com", "SUMMARY:Jour fixe", "RRULE:FREQ=WEEKLY;COUNT=3", start="20261123T090000"
)
HOLIDAY = vevent("frei@example.com", "SUMMARY:Feiertag", start="20261125T100000")


def _code(r: Any) -> tuple[int, str]:
    return r.status_code, r.json()["error"]["code"]


async def test_a_subscription_fills_a_read_only_calendar(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    calendars = (await moderated.viewer_client.get("/api/calendars")).json()["items"]
    [listed] = [c for c in calendars if c["id"] == made["calendar_id"]]
    assert listed["kind"] == "subscription" and listed["name"] == "Feiertage"

    result = (await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))).result
    assert (result.created, result.skipped) == (2, {})
    rows = await live_rows(session, made["calendar_id"])
    assert {(r.organizer_type, r.organizer_id) for r in rows} == {(PrincipalType.SYSTEM, SYSTEM_ID)}
    seen = await window(moderated.viewer_client, *NOV)
    assert sorted(o["title"] for o in seen) == ["Feiertag", "Jour fixe", "Jour fixe", "Jour fixe"]
    imported = await session.scalar(
        select(func.count()).select_from(AuditLog).where(AuditLog.action == "calendar.imported")
    )
    assert imported == 0  # a subscription fetches every hour: no audit per fetch

    # writing into it: 409 for everyone, its moderator too
    one = (await moderated.client.get(f"/api/events/{rows[0].id}")).json()
    body = {
        "title": "Eigener Termin",
        "starts_at": "2026-11-23T10:00:00+01:00",
        "ends_at": "2026-11-23T11:00:00+01:00",
        "time_zone": "Europe/Berlin",
    }
    refused = [
        await moderated.client.post(f"/api/calendars/{made['calendar_id']}/events", json=body),
        await patch(moderated.client, one, title="Anders"),
        await delete(moderated.client, one),
        await put_attendees(
            moderated.client, one, [person(moderated.viewer)], version=one["version"]
        ),
        await import_file(moderated.client, made["calendar_id"], ics(HOLIDAY)),
    ]
    assert [_code(r) for r in refused] == [(409, "calendar.read_only")] * len(refused)
    # a person's own reminder of a subscribed event is hers to set
    await remind(moderated.viewer_client, one["id"], 30)


async def test_the_calendar_mirrors_the_file(moderated: Moderated, session: AsyncSession) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))
    moved = vevent("frei@example.com", "SUMMARY:Feiertag (verlegt)", start="20261126T100000")
    again = await mirrored(session, made["id"], ics(moved))
    assert (again.result.updated, again.removed) == (1, 1)
    assert [(r.uid, r.title) for r in await live_rows(session, made["calendar_id"])] == [
        ("frei@example.com", "Feiertag (verlegt)")
    ]
    seen = await window(moderated.viewer_client, *NOV)
    assert [o["title"] for o in seen] == ["Feiertag (verlegt)"]


async def test_a_file_read_in_part_deletes_only_what_it_no_longer_holds(
    moderated: Moderated, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))
    monkeypatch.setattr(importing, "MAX_EVENTS", 1)
    other = vevent("neu@example.com", "SUMMARY:Neu", start="20261127T100000")
    partly = await mirrored(session, made["id"], ics(other, HOLIDAY))
    assert partly.result.skipped == {"ical.over_limit": 1}
    # the event past the limit keeps its row; the one the file no longer holds goes
    assert partly.removed == 1
    uids = [r.uid for r in await live_rows(session, made["calendar_id"])]
    assert uids == ["frei@example.com", "neu@example.com"]


async def test_an_event_without_a_readable_uid_holds_every_deletion(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))
    nameless = HOLIDAY.replace("UID:frei@example.com\r\n", "")
    held = await mirrored(session, made["id"], ics(nameless))
    assert held.result.skipped == {"ical.uid_missing": 1}
    assert held.removed == 0  # which stored event it was is unknown: nothing goes
    assert len(await live_rows(session, made["calendar_id"])) == 2


async def test_an_event_refused_when_written_keeps_its_row(
    moderated: Moderated, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))
    monkeypatch.setattr(importing, "IMPORT_WORK", -1)  # the budget spent at once
    spent = await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))
    assert (spent.result.left_out, spent.removed) == (2, 0)
    assert len(await live_rows(session, made["calendar_id"])) == 2


async def test_an_answer_that_is_no_calendar_changes_nothing(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))
    for page in (b"<html><body>Wartungsarbeiten</body></html>", b""):
        with pytest.raises(FetchFailed) as caught:
            await mirrored(session, made["id"], page)
        assert caught.value.code == "subscription.not_calendar"
    assert len(await live_rows(session, made["calendar_id"])) == 2


async def test_only_a_second_empty_answer_in_a_row_empties_the_calendar(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))
    first = await mirrored(session, made["id"], ics())
    assert (first.held_empty, first.removed) == (True, 0)  # an error page, maybe
    assert len(await live_rows(session, made["calendar_id"])) == 2
    await mirrored(session, made["id"], ics(HOLIDAY))  # not empty: the count starts anew
    assert (await mirrored(session, made["id"], ics())).held_empty
    # a calendar without events, twice in a row: it empties the subscription
    emptied = await mirrored(session, made["id"], ics())
    assert (emptied.held_empty, emptied.removed) == (False, 1)
    assert await live_rows(session, made["calendar_id"]) == []


async def test_a_write_that_left_events_out_is_partial(
    moderated: Moderated, session: AsyncSession
) -> None:
    made = await subscribe(moderated.client, moderated.space.id)
    assert not (await mirrored(session, made["id"], ics(WEEKLY, HOLIDAY))).partial
    hourly = vevent("stunde@example.com", "RRULE:FREQ=HOURLY")
    assert (await mirrored(session, made["id"], ics(HOLIDAY, hourly))).partial
    nameless = HOLIDAY.replace("UID:frei@example.com\r\n", "")
    assert (await mirrored(session, made["id"], ics(WEEKLY, nameless))).partial


async def test_an_external_calendar_is_listed_and_read_only(
    moderated: Moderated, session: AsyncSession
) -> None:
    """R8b-8: the database admits `external` (Task 13b); every reader knows it."""
    made = await subscribe(moderated.client, moderated.space.id)
    await mirrored(session, made["id"], ics(HOLIDAY))
    await session.execute(
        update(Calendar).where(Calendar.id == made["calendar_id"]).values(kind="external")
    )
    calendars = (await moderated.client.get("/api/calendars")).json()["items"]
    [listed] = [c for c in calendars if c["id"] == made["calendar_id"]]
    assert listed["kind"] == "external"
    [row] = await live_rows(session, made["calendar_id"])
    one = (await moderated.client.get(f"/api/events/{row.id}")).json()
    body = {
        "title": "Eigener Termin",
        "starts_at": "2026-11-23T10:00:00+01:00",
        "ends_at": "2026-11-23T11:00:00+01:00",
        "time_zone": "Europe/Berlin",
    }
    refused = [
        await moderated.client.post(f"/api/calendars/{made['calendar_id']}/events", json=body),
        await patch(moderated.client, one, title="Anders"),
    ]
    assert [_code(r) for r in refused] == [(409, "calendar.read_only")] * 2


async def test_an_event_that_left_the_file_is_deleted_with_all_that_hangs_on_it(
    moderated: Moderated, session: AsyncSession, clock: SettableClock
) -> None:
    """Ruling M10a B-1: a mirror keeps no tombstone. An event whose UID left the file
    goes whole (its overrides, attendees, reminders and their notifications by the
    foreign keys), announced with ids only; feeds stop listing it."""
    made = await subscribe(moderated.client, moderated.space.id)
    moved = vevent(
        "jour@example.com",
        "SUMMARY:Jour fixe (verlegt)",
        "RECURRENCE-ID;TZID=Europe/Berlin:20261130T090000",
        start="20261130T110000",
    )
    holiday = vevent(
        "frei@example.com",
        "SUMMARY:Feiertag",
        "ATTENDEE;CN=A:mailto:a@example.com",
        start="20261120T100000",
    )
    await mirrored(session, made["id"], ics(WEEKLY, moved, holiday))
    rows = await live_rows(session, made["calendar_id"])
    gone = {r.id for r in rows}
    [kept_holiday] = [r for r in rows if r.uid == "frei@example.com"]
    await remind(moderated.viewer_client, kept_holiday.id, 30)
    clock.set(datetime(2026, 11, 20, 8, 45, tzinfo=UTC))
    assert len(await fire_due(session, clock)) == 1
    assert len(await reminded(session, moderated.viewer)) == 1

    again = await mirrored(session, made["id"], ics(vevent("neu@example.com", "SUMMARY:Neu")))

    assert again.removed == 2
    left = await session.scalars(
        select(CalendarEvent.uid).where(CalendarEvent.calendar_id == made["calendar_id"])
    )
    assert list(left) == ["neu@example.com"]  # no tombstone, no override
    for table, column in (
        (CalendarEventReminder, CalendarEventReminder.event_id),
        (CalendarEventAttendee, CalendarEventAttendee.event_id),
        (Notification, Notification.calendar_event_id),
    ):
        count = await session.scalar(
            select(func.count()).select_from(table).where(column.in_(gone))
        )
        assert count == 0, table
    announced = (
        await session.scalars(
            select(EventOutbox).where(
                EventOutbox.type == "calendar_event.deleted", EventOutbox.subject_id.in_(gone)
            )
        )
    ).all()
    assert {e.subject_id for e in announced} == {r.id for r in rows if r.series_id is None}
    assert all(set(e.payload) <= {"calendar_id", "overrides"} for e in announced)


async def test_an_override_the_file_dropped_is_deleted_with_its_notifications(
    moderated: Moderated, session: AsyncSession, clock: SettableClock
) -> None:
    """Re-check RC-M10a-1: an exception the file no longer names (its series stays)
    leaves no tombstone either; its reminders and their notifications go along, and
    whoever held one is told her activity changed."""
    made = await subscribe(moderated.client, moderated.space.id)
    moved = vevent(
        "jour@example.com",
        "SUMMARY:Jour fixe (verlegt)",
        "RECURRENCE-ID;TZID=Europe/Berlin:20261130T090000",
        start="20261130T110000",
    )
    await mirrored(session, made["id"], ics(WEEKLY, moved))
    [override] = [r for r in await live_rows(session, made["calendar_id"]) if r.series_id]
    await remind(moderated.viewer_client, override.id, 30)
    clock.set(datetime(2026, 11, 30, 9, 45, tzinfo=UTC))
    assert len(await fire_due(session, clock)) == 1

    def told() -> Any:
        return select(func.count()).where(
            EventOutbox.type == "activity.changed", EventOutbox.subject_id == moderated.viewer.id
        )

    before = await session.scalar(told())
    await mirrored(session, made["id"], ics(WEEKLY))

    left = await session.scalars(
        select(CalendarEvent.series_id).where(CalendarEvent.calendar_id == made["calendar_id"])
    )
    assert list(left) == [None]  # the series alone: no tombstone of the exception
    held = select(func.count()).where(Notification.calendar_event_id == override.id)
    assert await session.scalar(held) == 0
    assert (await session.scalar(told()) or 0) > (before or 0)
