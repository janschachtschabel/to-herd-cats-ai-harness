"""Re-check of the fix wave of M10 task 6 (reminders).

RC6-1: an all-day occurrence's reminder is reckoned at its day's midnight in the
calendar's zone and stored (`occurs_at`), but a change of the calendar's zone reckons
nothing anew. The firing then words the stored instant as a day in the new zone (the
day before), and its next reckoning finds the same day's occurrence at its new
midnight "after" the one reminded of: the day reminds twice, once by the wrong day.

RC6-2: a moved occurrence reminds again at its new time, but the notification of its
old time stays: the person's activity holds two reminders of one single event, one of
them naming a start the event no longer has."""

from datetime import timedelta
from typing import Any

from sqlalchemy import select

from app.modules.calendars.reminder_models import CalendarEventReminder
from tests.factories import MakeUser
from tests.factories_calendar import new_event
from tests.factories_invitations import team
from tests.factories_reminders import FIRST, at, clock, event_reminder, fire_due, remind, reminded
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = ["clock"]


async def test_an_all_day_reminder_survives_a_change_of_the_calendars_zone(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)  # the calendar: Europe/Berlin
    event = await new_event(
        t.organiser_client,
        t.calendar["id"],
        starts_at=None,
        ends_at=None,
        time_zone=None,
        all_day=True,
        first_day="2026-11-24",
        last_day="2026-11-24",
    )
    await remind(t.reader_client, event["id"], 60)
    r = await t.organiser_client.patch(
        f"/api/calendars/{t.calendar['id']}",
        json={"time_zone": "America/New_York", "version": t.calendar["version"]},
    )
    assert r.status_code == 200, r.text
    for hour in range(72):  # from T0 (20 November) well past the day, hour by hour
        clock.set(at("2026-11-22T12:00Z") + timedelta(hours=hour))
        await fire_due(session, clock)
    assert await reminded(session, t.reader) == [event_reminder(event, "2026-11-24T00:00Z")]


async def test_a_moved_event_leaves_no_reminder_of_its_old_time(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: Any, clock: SettableClock
) -> None:
    t = await team(make_client, make_user, make_space)
    event = await new_event(t.organiser_client, t.calendar["id"])  # FIRST, default 10 minutes
    clock.set(FIRST - timedelta(minutes=9))
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    version = (await t.organiser_client.get(f"/api/events/{event['id']}")).json()["version"]
    r = await t.organiser_client.patch(
        f"/api/events/{event['id']}",
        json={
            "version": version,
            "starts_at": "2026-11-23T10:30:00+01:00",
            "ends_at": "2026-11-23T11:30:00+01:00",
        },
    )
    assert r.status_code == 200, r.text
    reminder = await session.scalar(select(CalendarEventReminder))
    await session.refresh(reminder)
    clock.set(reminder.next_at)
    assert [f.outcome for f in await fire_due(session, clock)] == ["sent"]
    assert await reminded(session, t.organiser) == [event_reminder(event, "2026-11-23T09:30Z")]
