"""Moving a series' rule along with its start (review M10 task 11, R11-6): pure, no
database.

A change that moves a series' start on the wall clock and names no rule of its own
(`scope=all`, and the part `scope=following` splits off) moves the rule with it, so
every occurrence moves by the same wall-time difference and a counted rule keeps its
count (plan M10 I5: the total stays):

- `UNTIL` moves by the difference, read on the series' old wall clock and written in
  its new zone (a date: by the days moved);
- plain weekdays move by the days moved (`WKST` too where a weekly rule with an
  `INTERVAL` above one and several weekdays would otherwise change weeks);
- the day of the month, the month and the n-th (or n-th last) weekday the old start
  stood on are read again from the new start; any other day of the month moves by the
  days.

A rule whose days cannot move that way (`BYSETPOS`, a day past a month's bounds, a
numbered weekday the start did not stand on, months named across a change of month)
keeps its days; only its `UNTIL` moves.
"""

import calendar
import dataclasses
from datetime import UTC, date, datetime, timedelta

from app.modules.calendars import zones
from app.modules.calendars.recurrence_rule import Freq, ParsedRule, RuleInvalid, parse_rule


def moved_rule(
    text: str | None,
    old: datetime,
    new: datetime,
    *,
    old_zone: str | None,
    new_zone: str | None,
) -> str | None:
    """The rule `text` of a series whose start moves from the wall time `old` (in
    `old_zone`; None: UTC or all-day) to `new` (in `new_zone`)."""
    if text is None:
        return None
    rule = parse_rule(text)
    days = (new.date() - old.date()).days
    moved = _days_moved(rule, old, new, days) if days else rule
    until = _until(rule.until, new - old, days, old_zone, new_zone)
    return dataclasses.replace(moved, until=until).text


def _until(
    until: date | datetime | None,
    delta: timedelta,
    days: int,
    old_zone: str | None,
    new_zone: str | None,
) -> date | datetime | None:
    if until is None:
        return None
    if not isinstance(until, datetime):
        return until + timedelta(days=days)
    wall = until.replace(tzinfo=None) if old_zone is None else zones.wall(until, old_zone)
    if new_zone is None:
        return (wall + delta).replace(tzinfo=UTC)
    return zones.localise(wall + delta, new_zone).astimezone(UTC)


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
        wkst=_week_start(rule, days),
    )
    try:
        return parse_rule(moved.text)  # canonical, and a rule that can be
    except RuleInvalid:
        return rule


def _length(day: datetime) -> int:
    return calendar.monthrange(day.year, day.month)[1]


def _nth(day: datetime, *, last: bool) -> tuple[int, int]:
    """The weekday of `day` with its place in the month (counted from the end)."""
    if last:
        return day.weekday(), -((_length(day) - day.day) // 7 + 1)
    return day.weekday(), (day.day - 1) // 7 + 1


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
            return (_nth(new, last=last),)
    return None


def _week_start(rule: ParsedRule, days: int) -> int:
    """`WKST`, moved where a weekly rule's weeks would otherwise hold other days."""
    if rule.freq is not Freq.WEEKLY or rule.interval == 1 or len(rule.byday) < 2:
        return rule.wkst
    places = [(day - rule.wkst) % 7 + days for day, _ in rule.byday]
    if 0 <= min(places) and max(places) <= 6:
        return rule.wkst
    return (rule.wkst + days) % 7


def _month_days(
    values: tuple[int, ...], old: datetime, new: datetime, days: int
) -> tuple[int, ...] | None:
    if not values:
        return ()
    if len(values) == 1:
        if values[0] == old.day:
            return (new.day,)
        if values[0] == old.day - _length(old) - 1:
            return (new.day - _length(new) - 1,)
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
