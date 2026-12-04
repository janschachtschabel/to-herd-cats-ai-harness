"""How close a series' occurrences come to each other (review M10 task 3a, R3a-1):
pure, on `recurrence.walls`.

A series whose occurrences last longer than the shortest gap between two consecutive
ones lies on top of itself; a daily one lasting six years runs 2,191 times at every
instant and closes every window that reaches its calendar. Every write path refuses it
(`event_times.check`, `event.series_overlaps`).

- The gap is read on the series' wall clock (its zone's), so a daily 24-hour shift
  stays allowed across a clock change; its occurrences then overlap by the hour the
  clocks skip, twice a year at most, which no window notices.
- Deleted occurrences (EXDATEs) count as occurrences: deleting one does not let its
  neighbours grow into its place, and restoring it needs no second check.
- Bounded work: a counted series and one without a rule have at most 5,500
  occurrences (`COUNT` ≤ 5,000, 500 RDATEs) and are read whole. An endless one, or
  one with `UNTIL`, is read for its first `GAP_SAMPLE` occurrences, and every later
  RDATE among its neighbours (the rule jumps there, `recurrence_jump`). A rule's
  pattern repeats within its period, so a gap first met beyond the sample is a rare
  calendar coincidence (a leap day, a fifth weekday) that lets two occurrences touch
  at most.
- Without a scan (review M10 task 7b, R7b-3): a rule that names at most one occurrence
  per period and a series without RDATEs has gaps of at least `gap_floor` (DAILY: its
  interval in days; WEEKLY with one weekday or none: 7 × interval; MONTHLY on one day
  of the month or one numbered weekday or the start's day: 28 × interval; YEARLY in one
  month on one day or one numbered weekday, or the start's date: 358 × interval, a
  numbered weekday moving by up to 7 days a year). A series no longer than that floor
  cannot overlap itself after its second occurrence; the start (DTSTART, always the
  first occurrence) may lie off the rule, so `overlaps_itself` then reads the first two
  occurrences alone (about one period); any other series is scanned as above.
  `tests/test_recurrence_gaps_floor.py` checks the floor against the scan.
"""

from collections.abc import Iterable
from datetime import datetime, timedelta
from itertools import islice, pairwise

from app.modules.calendars import recurrence_cost
from app.modules.calendars.recurrence import HORIZON, SLACK, Series, walls
from app.modules.calendars.recurrence_cost import Spend
from app.modules.calendars.recurrence_jump import Counter
from app.modules.calendars.recurrence_rule import Freq, ParsedRule

GAP_SAMPLE = 1000
_PERIOD_FLOOR_DAYS = {Freq.DAILY: 1, Freq.WEEKLY: 7, Freq.MONTHLY: 28, Freq.YEARLY: 358}


def gap_floor(rule: ParsedRule) -> timedelta | None:
    """The least gap two consecutive occurrences of `rule` can have when it names at
    most one per period (see the module); None when it may name more."""
    numbered_one = len(rule.byday) == 1 and rule.byday[0][1] != 0
    if rule.bysetpos:
        return None
    if rule.freq is Freq.DAILY:
        one = True
    elif rule.freq is Freq.WEEKLY:
        one = len(rule.byday) <= 1 and not rule.bymonthday
    elif rule.freq is Freq.MONTHLY:
        one = (len(rule.bymonthday) == 1) or (
            not rule.bymonthday and (numbered_one or not rule.byday)
        )
    else:
        in_one_month = len(rule.bymonth) == 1  # a BYxxx day without it is every month's
        days = in_one_month and len(rule.bymonthday) == 1 and not rule.byday
        weekday = in_one_month and numbered_one and not rule.bymonthday
        start = len(rule.bymonth) <= 1 and not rule.bymonthday and not rule.byday
        one = days or weekday or start
    return timedelta(days=_PERIOD_FLOOR_DAYS[rule.freq] * rule.interval) if one else None


def _shortest(found: Iterable[datetime]) -> timedelta | None:
    return min((b - a for a, b in pairwise(found)), default=None)


def _charge(spend: Spend | None, series: Series, lo: datetime, counter: Counter) -> None:
    if spend is not None:
        spend(recurrence_cost.scan(series.rule, lo, counter))


def shortest_gap(series: Series, *, spend: Spend | None = None) -> timedelta | None:
    """The shortest wall-clock gap between two consecutive occurrences of the series
    (deleted ones included); None for a series of one. `spend` is charged each pass."""
    rule = series.rule
    counter = Counter()
    every = walls(series, series.start, HORIZON, counter, keep_exdates=True)
    if rule is None or rule.count is not None:
        whole = _shortest(every)
        _charge(spend, series, series.start, counter)
        return whole
    sample = list(islice(every, GAP_SAMPLE))
    _charge(spend, series, series.start, counter)
    gaps = [_shortest(sample)]
    if len(sample) == GAP_SAMPLE:
        reach = series.duration + SLACK
        for rdate in sorted(set(series.rdates)):
            if rdate > sample[-1]:
                near_counter = Counter()
                near = walls(series, rdate - reach, rdate + reach, near_counter, keep_exdates=True)
                gaps.append(_shortest(near))
                _charge(spend, series, rdate - reach, near_counter)
    return min((gap for gap in gaps if gap is not None), default=None)


def overlaps_itself(series: Series, *, spend: Spend | None = None) -> bool:
    """Whether an occurrence of the series lasts past the start of the next one."""
    rule = series.rule
    floor = gap_floor(rule) if rule is not None and not series.rdates else None
    if floor is not None and series.duration <= floor:
        counter = Counter()
        first = list(islice(walls(series, series.start, HORIZON, counter, keep_exdates=True), 2))
        _charge(spend, series, series.start, counter)
        return len(first) == 2 and series.duration > first[1] - first[0]
    gap = shortest_gap(series, spend=spend)
    return gap is not None and series.duration > gap
