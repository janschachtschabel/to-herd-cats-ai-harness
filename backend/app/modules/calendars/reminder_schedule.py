"""When a reminder is next due (plan M10 decision 8, I6): reckoned over the event row's
effective occurrences (`expansion.effective`: an override at its own time, the series
without its EXDATEs and without each occurrence an override took), never over a copy
of the expansion.

- `next_occurrence(event, taken, after, zone)`: the first effective occurrence of the
  row that starts after `after`, looked for in windows from `after` on, each twice as
  long as the one before (a day, two, four, ...), until one holds an occurrence or the
  row has none left (`recurs_until`, the years the calendar knows). An all-day
  occurrence starts at its day's midnight in the calendar's zone. A cancelled row or
  a tombstone has none.
- `reschedule(session, events)`: every reminder of the rows, locked (a firing that
  holds one finishes first) and read afresh, gets its `next_at`: `minutes` before the
  first occurrence that starts after now and after the occurrence it last reminded of
  (`reminded_for`), so a reckoning never brings back one it fired, as long as the row
  still has that occurrence where it was; one still to come that moved (earlier or
  later) or went is forgotten, so the moved occurrence reminds once at its new time.
  Each row's occurrences are reckoned once per instant asked (`Reckoning`), however
  many reminders it has. Every write of an event that may place occurrences anew
  reckons its reminders (`reminder_effects`, through `event_writes.ON_ANNOUNCE`), so
  a moved event moves its reminders.
- `advance`: the same for one reminder the due loop just fired or skipped.

The time comes from `CLOCK` (`core/clock.py`; tests set their own), the due loop's
from its clock.
"""

import logging
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import SYSTEM_CLOCK, Clock
from app.modules.calendars.event_models import CalendarEvent, EventStatus
from app.modules.calendars.event_repository import ALL_DAY_REACH, EventRepository
from app.modules.calendars.event_times import floating_day
from app.modules.calendars.expansion import Budget, Taken, TooDense, effective
from app.modules.calendars.recurrence import Occurrence
from app.modules.calendars.recurrence_series import LATEST
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.calendars.reminder_repository import ReminderRepository

logger = logging.getLogger(__name__)

CLOCK: Clock = SYSTEM_CLOCK  # tests set one of their own
FIRST_SPAN = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class Upcoming:
    """An occurrence as an instant: its start and end (all-day: its days' midnights in
    the calendar's zone)."""

    start: datetime
    end: datetime


@dataclass(frozen=True, slots=True)
class Row:
    """An event row with what reckoning its occurrences needs: the occurrences its
    overrides took (a series), and its calendar's zone (for all-day days)."""

    event: CalendarEvent
    taken: Taken
    zone: str


def _upcoming(occurrence: Occurrence, event: CalendarEvent, zone: str) -> Upcoming:
    if not event.all_day:
        return Upcoming(occurrence.start, occurrence.end)
    return Upcoming(floating_day(occurrence.start, zone), floating_day(occurrence.end, zone))


def next_occurrence(row: Row, after: datetime) -> Upcoming | None:
    """The first effective occurrence of the row that starts after `after`."""
    event = row.event
    if event.deleted_at is not None or event.status == EventStatus.CANCELLED:
        return None
    last = None if event.recurs_until is None else event.recurs_until + ALL_DAY_REACH
    budget, start, span = Budget(), after, FIRST_SPAN
    while start < LATEST and (last is None or start < last):
        end = start + span
        try:
            found = effective([event], row.taken, start, end, viewer_zone=row.zone, budget=budget)
        except TooDense:
            logger.warning("calendar.reminder_too_dense", extra={"event_id": str(event.id)})
            return None
        later = [u for u in (_upcoming(o, event, row.zone) for o, _ in found) if u.start > after]
        if later:
            return min(later, key=lambda u: u.start)
        start, span = end, span * 2
    return None


class Reckoning:
    """The occurrences of event rows reckoned once per row and instant, however many
    reminders ask (review M10 task 6, R6-6)."""

    def __init__(self) -> None:
        self._next: dict[tuple[uuid.UUID, datetime], Upcoming | None] = {}

    def next_after(self, row: Row, after: datetime) -> Upcoming | None:
        key = (row.event.id, after)
        if key not in self._next:
            self._next[key] = next_occurrence(row, after)
        return self._next[key]

    def still_occurs(self, row: Row, start: datetime) -> bool:
        """Whether the row still has an occurrence starting at `start`."""
        found = self.next_after(row, start - timedelta(microseconds=1))
        return found is not None and found.start == start


def advance(
    reminder: CalendarEventReminder, row: Row, now: datetime, reckoning: Reckoning | None = None
) -> None:
    """The reminder's next due time: before the first occurrence that starts after
    `now` and after the one it last reminded of (NULL: none is left)."""
    after = max(now, reminder.reminded_for) if reminder.reminded_for else now
    upcoming = (reckoning or Reckoning()).next_after(row, after)
    reminder.occurs_at = None if upcoming is None else upcoming.start
    reminder.next_at = (
        None if upcoming is None else upcoming.start - timedelta(minutes=reminder.minutes)
    )


def forget_moved(
    reminder: CalendarEventReminder, row: Row, now: datetime, reckoning: Reckoning
) -> None:
    """A reminded occurrence still to come that the row no longer has where it was (the
    event moved, earlier or later, or the occurrence went) is forgotten, so the
    occurrence reminds again at its new time (decision 8; review M10 task 6, R6-3);
    one left where it was stays reminded of."""
    then = reminder.reminded_for
    if then is not None and then > now and not reckoning.still_occurs(row, then):
        reminder.reminded_for = None


async def rows(
    session: AsyncSession, org_id: uuid.UUID, ids: list[uuid.UUID]
) -> dict[uuid.UUID, Row]:
    """The event rows with what reckoning needs, by id."""
    found = await ReminderRepository(session, org_id).events(ids)
    series = [e.id for e, _ in found.values() if e.recurring and e.series_id is None]
    taken = await EventRepository(session, org_id).overridden(series)
    return {
        event_id: Row(event, {t for t in taken if t[0] == event_id}, zone)
        for event_id, (event, zone) in found.items()
    }


async def reschedule(
    session: AsyncSession, events: Iterable[CalendarEvent], *, now: datetime | None = None
) -> None:
    """Every reminder of the event rows reckoned anew (see the module)."""
    unique = {event.id: event for event in events}
    if not unique:
        return
    org_id = next(iter(unique.values())).org_id
    reminders = await ReminderRepository(session, org_id).lock_of_events(list(unique))
    if not reminders:
        return
    await session.flush()  # the rows as the write left them
    found = await rows(session, org_id, sorted({r.event_id for r in reminders}))
    moment, reckoning = now or CLOCK.now(), Reckoning()
    for reminder in reminders:
        row = found[reminder.event_id]
        forget_moved(reminder, row, moment, reckoning)
        advance(reminder, row, moment, reckoning)
    await session.flush()
