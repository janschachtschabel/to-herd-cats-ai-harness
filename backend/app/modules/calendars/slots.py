"""Free slots (plan M10 task 5, decisions 4 and 9): pure, no database.

`free_slots(busy, start=, end=, duration=, hours=, zone=, limit=)`: spans of exactly
`duration` in `[start, end)` that lie within the working hours of each day in `zone`
and outside every busy time of every person. Working hours are wall times of the zone
on the weekdays they name (ISO, Monday 1; standard Monday to Friday, 9 to 17); a day's
hours become instants by `zones.localise` (a start that falls into a gap begins after
it, a doubled hour is the first), so they keep their wall times across a change of
daylight saving time. Slots are laid one after another from the start of each free
gap (moved up to the 5-minute grid), the earliest first, at most `limit`.
"""

import bisect
import uuid
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from app.modules.calendars import zones
from app.modules.calendars.intervals import Interval, ceil_step, merged

WORKDAYS = frozenset({1, 2, 3, 4, 5})


def _workdays() -> frozenset[int]:
    return WORKDAYS


@dataclass(frozen=True, slots=True)
class WorkingHours:
    days: frozenset[int] = field(default_factory=_workdays)  # ISO weekdays, Monday 1
    start: time = time(9)
    end: time = time(17)


DEFAULT_HOURS = WorkingHours()


def free_slots(
    busy: Mapping[uuid.UUID, Sequence[Interval]],
    *,
    start: datetime,
    end: datetime,
    duration: timedelta,
    hours: WorkingHours,
    zone: str,
    limit: int = 10,
) -> list[Interval]:
    """See the module's docstring."""
    if duration <= timedelta(0):
        raise ValueError("a slot lasts")
    taken = merged(interval for intervals in busy.values() for interval in intervals)
    ends = [interval.end for interval in taken]
    found: list[Interval] = []
    for opening in _openings(start, end, hours, zone):
        for gap in _gaps(opening, taken, ends):
            at = ceil_step(gap.start)
            while at + duration <= gap.end:
                found.append(Interval(at, at + duration))
                if len(found) >= limit:
                    return found
                at += duration
    return found


def _openings(start: datetime, end: datetime, hours: WorkingHours, zone: str) -> Iterator[Interval]:
    """Each day's working hours as instants, cut to `[start, end)`, in order."""
    day = zones.wall(start, zone).date()
    last = zones.wall(end, zone).date()
    while day <= last:
        if day.isoweekday() in hours.days:
            opens = max(start, _at(day, hours.start, zone))
            closes = min(end, _at(day, hours.end, zone))
            if closes > opens:
                yield Interval(opens, closes)
        day += timedelta(days=1)


def _at(day: date, moment: time, zone: str) -> datetime:
    return zones.localise(datetime.combine(day, moment), zone)


def _gaps(opening: Interval, taken: list[Interval], ends: list[datetime]) -> Iterator[Interval]:
    """The parts of `opening` outside `taken` (sorted, disjoint; `ends` their ends)."""
    at = opening.start
    index = bisect.bisect_right(ends, at)
    while index < len(taken) and taken[index].start < opening.end:
        if taken[index].start > at:
            yield Interval(at, taken[index].start)
        at = max(at, taken[index].end)
        index += 1
    if at < opening.end:
        yield Interval(at, opening.end)
