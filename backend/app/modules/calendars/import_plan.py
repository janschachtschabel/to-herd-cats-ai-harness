"""An imported event's times, checked before anything is written (plan M10 task 7b,
decision 10): pure, so `importing` runs it in a worker thread (R7b-3).

- `plan`: every row's times through `event_times.check` (every write path does),
  charged to the import's budget (`spend`); a series with more RDATEs or EXDATEs than
  a calendar keeps (`DATES_MAX`) is `ical.over_limit`, a refusal of the check is
  counted by its code (`REFUSED`). A row whose stored times are the file's
  (`stored_times`, read beforehand where the rows live) costs its row work alone and
  is not checked again (R7b-3). `plan_one`: one row so (an occurrence imported alone).
- A single row whose start the file wrote in UTC (`utc_start`) keeps that instant:
  as a new row in the calendar's zone (Task 7a ruling 7), so a doubled hour's second
  pass stays there as `event_times.placed_series` reads it (re-check RC-M10a-4, the
  wall time read back would be its first pass); over a timed row in that row's zone,
  the stored times when the instants are the same (review M10a, B-2: a write never
  changes `tzid` only because a file wrote UTC; importing one's own export changes
  nothing).
"""

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from app.core.errors import ValidationFailed
from app.modules.calendars import zones
from app.modules.calendars.event_models import DATES_MAX, CalendarEvent
from app.modules.calendars.event_times import Checked, Times, check, series_of
from app.modules.calendars.ical import problems
from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.recurrence import Series, SeriesInvalid
from app.modules.calendars.recurrence_cost import Spend
from app.modules.calendars.recurrence_series import instant

ROW_WORK = 40  # a row's own work, as `expansion.ROW_WORK`
EVENT_REFUSED = "ical.event_refused"  # a check refused it for a reason reading allows
# A refusal of `event_times.check` as the problem it is in a file.
REFUSED = {
    **problems.FROM_SERIES,
    "event.too_long": "ical.too_long",
    "event.series_overlaps": "ical.series_overlaps",
}


@dataclass(frozen=True, slots=True)
class Planned:
    series: Checked
    overrides: dict[datetime, Checked]  # by recurrence id


def times_of(series: Series) -> Times:
    """A draft's series as a client would send its times."""
    if series.all_day:
        first = series.start.date()
        return Times(
            all_day=True,
            first_day=first,
            last_day=(series.start + series.duration - timedelta(days=1)).date(),
            rrule=series.rrule,
            rdates=series.rdates,
            exdates=series.exdates,
        )
    zone = series.tzid or "UTC"
    starts_at = zones.localise(series.start, zone)
    return Times(
        starts_at=starts_at,
        ends_at=starts_at + series.duration,
        tzid=zone,
        rrule=series.rrule,
        rdates=series.rdates,
        exdates=series.exdates,
    )


def stored_times(rows: Mapping[datetime | None, CalendarEvent]) -> dict[datetime | None, Checked]:
    """The stored rows' times as checked, by recurrence id (None: the series). Read
    where the rows live (the event loop); `plan` may then run in a thread."""
    found: dict[datetime | None, Checked] = {}
    for key, row in rows.items():
        try:
            series = series_of(row)
        except SeriesInvalid:
            continue
        found[key] = Checked(
            starts_at=row.starts_at,
            ends_at=row.ends_at,
            tzid=row.tzid,
            rrule=row.rrule,
            rdates=tuple(row.rdates),
            exdates=tuple(row.exdates),
            recurs_until=row.recurs_until,
            series=series,
        )
    return found


def _single(series: Series) -> bool:
    return series.rrule is None and not series.rdates and not series.exdates


def _at_instant(
    series: Series, utc_start: datetime | None, stored: Checked | None, zone: str
) -> Times | Checked | None:
    """A single row written in UTC, at the instant written: over a timed row the stored
    times when the instants are the same, else in the stored row's zone (B-2); a new
    row (or one over an all-day row) in the zone it was read in, the calendar's
    (RC-M10a-4). None: the file's times as read."""
    if utc_start is None or series.all_day or not _single(series):
        return None
    ends_at = utc_start + series.duration
    if stored is None or stored.tzid is None:
        return Times(starts_at=utc_start, ends_at=ends_at, tzid=series.tzid or zone)
    if _single(stored.series) and (stored.starts_at, stored.ends_at) == (utc_start, ends_at):
        return stored
    return Times(starts_at=utc_start, ends_at=ends_at, tzid=stored.tzid)


def _checked(
    series: Series,
    zone: str,
    spend: Spend,
    stored: Checked | None,
    utc_start: datetime | None = None,
) -> Checked:
    """`stored` if they are the file's times (they passed every check when written, so
    they are not checked again), else the file's times checked."""
    wanted = replace(
        series,
        rdates=tuple(sorted(set(series.rdates))),
        exdates=tuple(sorted(set(series.exdates))),
    )
    if stored is not None and stored.series == wanted:
        return stored
    kept = _at_instant(series, utc_start, stored, zone)
    if isinstance(kept, Checked):
        return kept
    return check(kept or times_of(series), zone, spend=spend)


def plan(
    draft: EventDraft,
    zone: str,
    spend: Spend,
    stored: Mapping[datetime | None, Checked] | None = None,
) -> Planned:
    """`stored`: the times of the rows the file is written over (`stored_times`); a
    row whose times are the file's costs its row work alone (R7b-3). Pure: it touches
    no row and no session, so `importing` runs it in a worker thread."""
    series = draft.series
    if len(series.rdates) > DATES_MAX or len(series.exdates) > DATES_MAX:
        raise Skip(problems.OVER_LIMIT)
    rows = stored or {}
    spend(ROW_WORK * (1 + len(draft.overrides)))
    try:
        checked = _checked(series, zone, spend, rows.get(None), draft.utc_start)
        overrides = {
            o.recurrence_id: _checked(o.series, zone, spend, rows.get(o.recurrence_id), o.utc_start)
            for o in draft.overrides
        }
    except ValidationFailed as refused:
        raise Skip(REFUSED.get(refused.code, EVENT_REFUSED)) from None
    return Planned(checked, overrides)


def plan_one(
    series: Series,
    zone: str,
    spend: Spend,
    stored: Checked | None = None,
    utc_start: datetime | None = None,
) -> Checked:
    """One row's times as `plan` checks them (an occurrence imported alone, R7b-1)."""
    spend(ROW_WORK)
    try:
        return _checked(series, zone, spend, stored, utc_start)
    except ValidationFailed as refused:
        raise Skip(REFUSED.get(refused.code, EVENT_REFUSED)) from None


def moved_from(series: Series | None, wall: datetime, row: CalendarEvent) -> bool:
    """Whether a new override `row` lies elsewhere than the occurrence `wall` of
    `series` (the series as its people answered it; None: unreadable, so moved)
    that it replaces: its start, end or kind (RC7b-1, as `invitation_effects.moved`
    judges a PATCH with `scope=this`)."""
    if series is None:
        return True
    start = instant(series, wall)
    natural = (start, start + series.duration, series.all_day)
    return (row.starts_at, row.ends_at, row.all_day) != natural
