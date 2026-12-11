"""Spans of time as free/busy and the free-slot search speak them (plan M10 task 5):
pure, instants only (aware, UTC), never an event's id, title or calendar.

- `rounded`: a busy time as it goes out, its start down and its end up to `STEP`
  (5 minutes from midnight UTC), so an answer does not tell an event's minute
  (decision 4: against probing).
- `merged`: sorted, every overlapping or touching pair joined, empty spans left out.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

STEP = timedelta(minutes=5)
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


@dataclass(frozen=True, order=True, slots=True)
class Interval:
    start: datetime
    end: datetime


def floor_step(moment: datetime) -> datetime:
    return moment - (moment - _EPOCH) % STEP


def ceil_step(moment: datetime) -> datetime:
    down = floor_step(moment)
    return down if down == moment else down + STEP


def rounded(interval: Interval) -> Interval:
    return Interval(floor_step(interval.start), ceil_step(interval.end))


def merged(intervals: Iterable[Interval]) -> list[Interval]:
    joined: list[Interval] = []
    for interval in sorted(i for i in intervals if i.end > i.start):
        if joined and interval.start <= joined[-1].end:
            if interval.end > joined[-1].end:
                joined[-1] = Interval(joined[-1].start, interval.end)
        else:
            joined.append(interval)
    return joined


def clipped(intervals: Iterable[Interval], start: datetime, end: datetime) -> list[Interval]:
    """The parts of `intervals` inside `[start, end)`, empty ones left out."""
    inside = (Interval(max(i.start, start), min(i.end, end)) for i in intervals)
    return [i for i in inside if i.end > i.start]
