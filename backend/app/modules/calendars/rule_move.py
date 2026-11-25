"""Moving a series' rule along with its start (review M10 task 11, R11-6, and its
re-check RC11-1 to RC11-5): pure, no database.

A change that moves a series' start on the wall clock and names no rule of its own
(`scope=all`, and the part `scope=following` splits off) moves the rule with it, also
across a change between timed and all-day. A counted rule always keeps its count
(plan M10 I5: the total stays).

- Daily and weekly rules move every occurrence by the same wall-time difference: plain
  weekdays move by the days moved (`WKST` too where a weekly rule with an `INTERVAL`
  above one would otherwise change weeks; the start counts among its days).
- Monthly and yearly forms are a new pattern, not a shift: the day of the month, the
  month and the n-th weekday the old start stood on are read again from the new start.
  A form read from the month's end (`-1FR`, a negative day) stays so while the new
  start lies in its month's last seven days, counted from it; otherwise the positive
  form is written, and a fifth weekday is written `-1XX` (never a fifth). Any other
  day of the month moves by the days. A series bounded by `UNTIL` may so gain or lose
  occurrences; overrides and EXDATEs that name none of the new pattern are dropped
  (`series_rebase`).
- `UNTIL` moves by the difference, read on the series' old wall clock and written in
  its new zone (a date: by the days moved; a moved time in a clock gap before the new
  start's time of day ends before the gap). Across a change of kind it is written in
  the new kind: an instant becomes the last day an occurrence starts on, a date the
  end of that day in the new zone.

A rule whose days cannot move that way (`BYSETPOS`, several days of the month past a
month's bounds, a numbered weekday the start did not stand on, months named across a
change of month) keeps its days; only its `UNTIL` moves.
"""

import calendar
import dataclasses
from datetime import UTC, date, datetime, time, timedelta

from app.modules.calendars import zones
from app.modules.calendars.recurrence_rule import Freq, ParsedRule, RuleInvalid, parse_rule


def moved_rule(
    text: str | None,
    old: datetime,
    new: datetime,
    *,
    old_zone: str | None,
    new_zone: str | None,
    all_day: bool | None = None,
) -> str | None:
    """The rule `text` of a series whose start moves from the wall time `old` (in
    `old_zone`; None: UTC or all-day) to `new` (in `new_zone`); `all_day`: whether the
    moved series is all-day, where it changes its kind (RC11-2)."""
    if text is None:
        return None
    rule = parse_rule(text)
    days = (new.date() - old.date()).days
    moved = _days_moved(rule, old, new, days) if days else rule
    if all_day is not None and all_day != (type(rule.until) is date):
        until = _until_of_kind(rule.until, old, days, old_zone, new_zone)
    else:
        until = _until(rule.until, new - old, days, old_zone, new_zone, new)
    return dataclasses.replace(moved, until=until).text


def _until_of_kind(
    until: date | datetime | None,
    old: datetime,
    days: int,
    old_zone: str | None,
    new_zone: str | None,
) -> date | datetime | None:
    """`UNTIL` written in the other kind: an instant becomes the last day an occurrence
    starts on (its wall day in the old zone; the day before where it ends before the
    start's time of day), a date the end of that day in the new zone; both moved by
    the days."""
    if until is None:
        return None
    if isinstance(until, datetime):
        wall = until.replace(tzinfo=None) if old_zone is None else zones.wall(until, old_zone)
        last = wall.date() - timedelta(days=1 if wall.time() < old.time() else 0)
        return last + timedelta(days=days)
    after = datetime.combine(until + timedelta(days=days + 1), time())
    start = after.replace(tzinfo=UTC) if new_zone is None else zones.localise(after, new_zone)
    return (start - timedelta(seconds=1)).astimezone(UTC)


def _until(
    until: date | datetime | None,
    delta: timedelta,
    days: int,
    old_zone: str | None,
    new_zone: str | None,
    new: datetime,
) -> date | datetime | None:
    if until is None:
        return None
    if not isinstance(until, datetime):
        return until + timedelta(days=days)
    wall = until.replace(tzinfo=None) if old_zone is None else zones.wall(until, old_zone)
    moved = wall + delta
    if new_zone is None:
        return moved.replace(tzinfo=UTC)
    instant = zones.localise(moved, new_zone)
    if zones.wall(instant, new_zone) != moved and new.time() > moved.time():
        # A gap time, moved on by the gap, would reach the start of that day: the
        # last instant before the gap keeps it out (RC11-3).
        return _before_gap(moved, new_zone)
    return instant.astimezone(UTC)


def _before_gap(wall: datetime, zone: str) -> datetime:
    """The last whole second before the clock gap the wall time `wall` falls in."""
    tz = zones.zone(zone)
    lo = wall.replace(tzinfo=tz, fold=1).astimezone(UTC)  # read with the later offset
    hi = wall.replace(tzinfo=tz, fold=0).astimezone(UTC)  # read with the earlier one
    offset = lo.astimezone(tz).utcoffset()
    while hi - lo > timedelta(seconds=1):
        mid = lo + (hi - lo) // 2
        mid -= timedelta(microseconds=mid.microsecond)
        if mid.astimezone(tz).utcoffset() == offset:
            lo = mid
        else:
            hi = mid
    return lo


def _days_moved(rule: ParsedRule, old: datetime, new: datetime, days: int) -> ParsedRule:
    if rule.bysetpos:
        return rule
    byday = _weekdays(rule, old, new, days)
    bymonthday = _month_days(rule.bymonthday, old, new, days)
    bymonth = _months(rule.bymonth, old, new)
    if byday is None or bymonthday is None or bymonth is None:
        return rule
    moved = dataclasses.replace(
        rule,
        byday=byday,
        bymonthday=bymonthday,
        bymonth=bymonth,
        wkst=_week_start(rule, old, days),
    )
    try:
        return parse_rule(moved.text)  # canonical, and a rule that can be
    except RuleInvalid:
        return rule


def _length(day: datetime) -> int:
    return calendar.monthrange(day.year, day.month)[1]


def _in_last_week(day: datetime) -> bool:
    return _length(day) - day.day < 7


def _nth(day: datetime, *, last: bool) -> tuple[int, int]:
    """The weekday of `day` with its place in the month (counted from the end)."""
    if last:
        return day.weekday(), -((_length(day) - day.day) // 7 + 1)
    return day.weekday(), (day.day - 1) // 7 + 1


def _nth_written(day: datetime, *, last: bool) -> tuple[int, int]:
    """The weekday a moved rule names for the start `day` (RC11-1): read from the end
    (`-1`) where the old rule was and `day` lies in its month's last week, else the
    n-th; a fifth weekday is the last one, so the rule keeps every month."""
    weekday, nth = _nth(day, last=False)
    if (last and _in_last_week(day)) or nth == 5:
        return weekday, -1
    return weekday, nth


def _weekdays(
    rule: ParsedRule, old: datetime, new: datetime, days: int
) -> tuple[tuple[int, int], ...] | None:
    if not any(n for _, n in rule.byday):
        return tuple(sorted(((day + days) % 7, 0) for day, _ in rule.byday))
    in_months = rule.freq is Freq.MONTHLY or (rule.freq is Freq.YEARLY and bool(rule.bymonth))
    if len(rule.byday) != 1 or not in_months:
        return None
    (only,) = rule.byday
    for last in (False, True):
        if only == _nth(old, last=last):
            return (_nth_written(new, last=last),)
    return None


def _week_start(rule: ParsedRule, old: datetime, days: int) -> int:
    """`WKST`, moved where a weekly rule's weeks would otherwise hold other days; the
    start counts among the rule's days even where it is none of them (RC11-4)."""
    if rule.freq is not Freq.WEEKLY or rule.interval == 1 or not rule.byday:
        return rule.wkst
    weekdays = {day for day, _ in rule.byday} | {old.weekday()}
    if len(weekdays) < 2:
        return rule.wkst
    places = [(day - rule.wkst) % 7 + days for day in weekdays]
    if 0 <= min(places) and max(places) <= 6:
        return rule.wkst
    return (rule.wkst + days) % 7


def _month_days(
    values: tuple[int, ...], old: datetime, new: datetime, days: int
) -> tuple[int, ...] | None:
    if not values:
        return ()
    if len(values) == 1:
        # re-read from the new start: from the end only while it stays in its
        # month's last week, else the day itself (RC11-1)
        from_end = values[0] == old.day - _length(old) - 1
        if values[0] == old.day or from_end:
            if from_end and _in_last_week(new):
                return (new.day - _length(new) - 1,)
            return (new.day,)
    moved = tuple(d + days for d in values)
    if all(
        (1 <= m <= 31) if d > 0 else (-31 <= m <= -1) for d, m in zip(values, moved, strict=True)
    ):
        return tuple(sorted(moved))
    return None


def _months(values: tuple[int, ...], old: datetime, new: datetime) -> tuple[int, ...] | None:
    if not values or old.month == new.month:
        return values
    if values == (old.month,):
        return (new.month,)
    return None
