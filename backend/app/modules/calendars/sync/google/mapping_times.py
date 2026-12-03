"""Times between Google's events and a `Series` (plan M10 task 14): pure.

- Google writes a start or end as `{"date"}` (all-day; the end's date is the day
  after the last) or `{"dateTime", "timeZone"}` (RFC 3339; the zone is required for a
  series and optional for a single event). A zone that is no IANA name we take, or
  none, reads in the calendar's zone (`zone`): a single event then keeps its instant
  (`When.zoned` False, the draft's `utc_start`: the import keeps a stored row's zone).
- `recurrence` lines (`RRULE`, `RDATE`, `EXDATE`) are read by the iCalendar reader
  (`ical.reading`, lenient about forms: UNTIL as a date, an EXDATE in UTC or as a
  date) from a VEVENT made of the series' start, its length and those lines alone,
  each checked first (its name, printable, at most `MAX_LINE` characters, at most
  `MAX_LINES`). A rule the reader does not take reads as no series (`None`).
- Out: a wall time of a series as Google's time object (the instant with its offset
  in the series' zone, and the zone), the end by the length, and the series' rule,
  RDATEs and EXDATEs as lines.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from app.modules.calendars import zones
from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.ical.reading import parse
from app.modules.calendars.recurrence import Series
from app.modules.calendars.recurrence_series import instant

MAX_LINES = 50
MAX_LINE = 8192
_LINE = re.compile(r"(RRULE|RDATE|EXDATE)[;:][\x20-\x7e]+")
_READ_LIMIT = 1  # one event


class Unreadable(ValueError):
    """A time Google wrote that we cannot read."""


@dataclass(frozen=True, slots=True)
class When:
    all_day: bool
    wall: datetime  # naive: in `zone`, or 00:00 of the day
    zone: str | None  # None for all-day
    instant: datetime  # aware; all-day: 00:00 UTC of the day
    zoned: bool  # Google named the zone (else the calendar's is taken)


def _zone_or(name: object, fallback: str) -> tuple[str, bool]:
    if isinstance(name, str):
        try:
            zones.zone(name)
            return name, True
        except zones.ZoneUnknown:
            pass
    return fallback, False


def when(obj: object, zone: str) -> When:
    if not isinstance(obj, Mapping):
        raise Unreadable()
    day, moment = obj.get("date"), obj.get("dateTime")
    try:
        if isinstance(day, str):
            first = date.fromisoformat(day)
            midnight = datetime.combine(first, time())
            return When(True, midnight, None, midnight.replace(tzinfo=UTC), True)
        if not isinstance(moment, str):
            raise Unreadable()
        name, zoned = _zone_or(obj.get("timeZone"), zone)
        parsed = datetime.fromisoformat(moment)
        at = zones.localise(parsed, name) if parsed.tzinfo is None else parsed.astimezone(UTC)
        return When(False, zones.wall(at, name).replace(microsecond=0), name, at, zoned)
    except (ValueError, OverflowError):
        raise Unreadable() from None


def length(start: When, end_obj: object, zone: str) -> timedelta:
    """The event's length; an end missing or before the start reads as none (a day
    for an all-day event)."""
    try:
        end = when(end_obj, zone)
    except Unreadable:
        end = None
    if start.all_day:
        days = (end.wall.date() - start.wall.date()).days if end is not None else 1
        return timedelta(days=max(days, 1))
    if end is None or end.all_day:
        return timedelta()
    return timedelta(seconds=max(int((end.instant - start.instant).total_seconds()), 0))


def _stamp(wall: datetime, all_day: bool) -> str:
    return wall.strftime("%Y%m%d") if all_day else wall.strftime("%Y%m%dT%H%M%S")


def recurring(start: When, duration: timedelta, lines: Sequence[str]) -> Series | None:
    """The series the lines make from `start`; None when the reader does not take it."""
    checked = [line for line in lines if len(line) <= MAX_LINE and _LINE.fullmatch(line)]
    if not checked or len(checked) != len(lines) or len(lines) > MAX_LINES:
        return None
    if start.all_day:
        head = [f"DTSTART;VALUE=DATE:{_stamp(start.wall, True)}", f"DURATION:P{duration.days}D"]
    else:
        seconds = int(duration.total_seconds())
        head = [f"DTSTART;TZID={start.zone}:{_stamp(start.wall, False)}", f"DURATION:PT{seconds}S"]
    text = "\r\n".join(
        ["BEGIN:VCALENDAR", "BEGIN:VEVENT", "UID:x", *head, *checked, "END:VEVENT", "END:VCALENDAR"]
    )
    parsed = parse(text.encode(), default_zone=start.zone or "UTC", limit=_READ_LIMIT)
    found = [e for e in parsed.events if isinstance(e, EventDraft)]
    if len(found) != 1 or (found[0].series.rrule is None and not found[0].series.rdates):
        return None
    return found[0].series


def time_obj(series: Series, wall: datetime) -> dict[str, Any]:
    if series.all_day:
        return {"date": wall.date().isoformat()}
    assert series.tzid is not None
    at = instant(series, wall).astimezone(zones.zone(series.tzid))
    return {"dateTime": at.isoformat(), "timeZone": series.tzid}


def end_obj(series: Series) -> dict[str, Any]:
    if series.all_day:
        return {"date": (series.start + series.duration).date().isoformat()}
    assert series.tzid is not None
    at = (instant(series, series.start) + series.duration).astimezone(zones.zone(series.tzid))
    return {"dateTime": at.isoformat(), "timeZone": series.tzid}


def recurrence_lines(series: Series) -> list[str]:
    """The rule, RDATEs and EXDATEs as Google's `recurrence` (empty for a single)."""
    if series.rrule is None and not series.rdates:
        return []
    lines = [f"RRULE:{series.rrule}"] if series.rrule else []
    form = "VALUE=DATE" if series.all_day else f"TZID={series.tzid}"
    for name, walls in (("RDATE", series.rdates), ("EXDATE", series.exdates)):
        if walls:
            values = ",".join(_stamp(w, series.all_day) for w in sorted(walls))
            lines.append(f"{name};{form}:{values}")
    return lines
