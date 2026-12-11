"""Module review M10a, B-5: a single event at the second pass of a doubled hour keeps
its stored instant on every path (window, export, feed, free/busy, reminders). On
31 October 2027 02:30 happens twice in Berlin (00:30Z and 01:30Z); a series' wall time
still reads as the first (decision 6)."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.reminder_models import CalendarEventReminder
from tests.factories import MakeUser
from tests.factories_calendar import new_event, window
from tests.factories_feeds import feeds_on, fetch, new_feed, unfolded
from tests.factories_freebusy import busy
from tests.factories_ical import export_ics, import_ics
from tests.factories_invitations import team
from tests.factories_reminders import clock
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock

__all__ = ["clock"]

NIGHT = ("2027-10-30T00:00:00Z", "2027-11-01T00:00:00Z")


async def test_a_single_event_in_the_second_pass_stays_there_on_every_path(
    make_client: Any,
    make_user: MakeUser,
    make_space: MakeSpace,
    session: AsyncSession,
    owner: Any,
    clock: SettableClock,
) -> None:
    at = await team(make_client, make_user, make_space)
    client = at.organiser_client
    event = await new_event(
        client,
        at.calendar["id"],
        title="Zweite Stunde",
        starts_at="2027-10-31T01:30:00Z",
        ends_at="2027-10-31T02:00:00Z",
        time_zone="Europe/Berlin",
    )
    [shown] = [o for o in await window(client, *NIGHT) if o["event_id"] == event["id"]]
    assert (shown["start"], shown["end"]) == (event["starts_at"], event["ends_at"])

    exported = (await export_ics(client, at.calendar["id"])).decode()
    assert "DTSTART:20271031T013000Z" in exported.replace("\r\n ", "")

    await feeds_on(owner)
    feed = await new_feed(client, calendar_id=at.calendar["id"])
    assert "DTSTART:20271031T013000Z" in unfolded(await fetch(client, feed["id"], feed["secret"]))

    spans = await busy(client, [at.organiser], *NIGHT)
    assert spans[str(at.organiser.id)] == [("2027-10-31T01:30:00Z", "2027-10-31T02:00:00Z")]
    reminder = await session.scalar(
        select(CalendarEventReminder).where(CalendarEventReminder.event_id == event["id"])
    )
    assert reminder is not None
    assert reminder.occurs_at == datetime(2027, 10, 31, 1, 30, tzinfo=UTC)

    result = await import_ics(client, at.calendar["id"], exported.encode())
    assert (result["updated"], result["unchanged"]) == (0, 1)
    again = (await client.get(f"/api/events/{event['id']}")).json()
    assert (again["starts_at"], again["version"]) == (event["starts_at"], event["version"])
