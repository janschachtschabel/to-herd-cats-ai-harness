"""R7b-3: `gap_floor` is a true lower bound of the gaps between a rule's matches (a
series starting on one), so answering `overlaps_itself` from the floor and the first
gap never lets an overlapping series through."""

from datetime import datetime, timedelta

import pytest

from app.modules.calendars.recurrence import HORIZON, walls
from app.modules.calendars.recurrence_gaps import gap_floor, overlaps_itself, shortest_gap
from app.modules.calendars.recurrence_jump import Counter
from app.modules.calendars.recurrence_rule import parse_rule
from app.modules.calendars.recurrence_series import Series

FLOORED = (
    "FREQ=DAILY",
    "FREQ=DAILY;INTERVAL=3",
    "FREQ=DAILY;BYDAY=MO,WE",
    "FREQ=DAILY;BYMONTH=2;BYMONTHDAY=29",
    "FREQ=WEEKLY",
    "FREQ=WEEKLY;INTERVAL=2;BYDAY=FR",
    "FREQ=WEEKLY;BYMONTH=1,7;BYDAY=TU",
    "FREQ=MONTHLY",
    "FREQ=MONTHLY;BYMONTHDAY=31",
    "FREQ=MONTHLY;BYMONTHDAY=-1",
    "FREQ=MONTHLY;BYMONTHDAY=-28",
    "FREQ=MONTHLY;INTERVAL=2;BYMONTHDAY=-1",
    "FREQ=MONTHLY;BYDAY=1MO",
    "FREQ=MONTHLY;BYDAY=-1FR",
    "FREQ=MONTHLY;BYDAY=5SU",
    "FREQ=MONTHLY;INTERVAL=4;BYDAY=2TH",
    "FREQ=MONTHLY;BYMONTHDAY=13;BYDAY=FR",
    "FREQ=YEARLY",
    "FREQ=YEARLY;INTERVAL=2",
    "FREQ=YEARLY;BYMONTH=3",
    "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=29",
    "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1",
    "FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU",
    "FREQ=YEARLY;BYMONTH=11;BYDAY=4TH",
)
UNFLOORED = (
    "FREQ=WEEKLY;BYDAY=MO,TU",
    "FREQ=MONTHLY;BYDAY=MO",
    "FREQ=MONTHLY;BYMONTHDAY=1,15",
    "FREQ=MONTHLY;BYDAY=1MO,3MO",
    "FREQ=MONTHLY;BYDAY=MO,TU;BYSETPOS=1",
    "FREQ=YEARLY;BYMONTHDAY=1",
    "FREQ=YEARLY;BYDAY=20MO",
    "FREQ=YEARLY;BYMONTH=1,7",
    "FREQ=YEARLY;BYMONTH=3;BYDAY=SU",
)
STARTS = (
    datetime(2026, 1, 31, 9),
    datetime(2027, 2, 28, 23, 30),
    datetime(2028, 2, 29, 0, 0),
    datetime(2026, 3, 29, 2, 30),  # a clock gap in Berlin
    datetime(1900, 12, 31, 12),
)


def _series(rrule: str, start: datetime, duration: timedelta, **more: object) -> Series:
    return Series(start, duration, "Europe/Berlin", False, rrule, **more)  # type: ignore[arg-type]


@pytest.mark.parametrize("rrule", FLOORED)
def test_the_floor_is_never_above_the_gap_the_scan_finds(rrule: str) -> None:
    floor = gap_floor(parse_rule(rrule))
    assert floor is not None
    for start in STARTS:
        found = list(walls(_series(rrule, start, timedelta(hours=1)), start, HORIZON, Counter()))
        later = shortest_gap(_series(rrule, found[1], timedelta(hours=1)))
        assert later is None or floor <= later, (rrule, start, later)


@pytest.mark.parametrize("rrule", UNFLOORED)
def test_a_rule_that_may_name_more_per_period_has_no_floor(rrule: str) -> None:
    assert gap_floor(parse_rule(rrule)) is None


@pytest.mark.parametrize("rrule", FLOORED + UNFLOORED)
def test_the_answer_from_the_floor_is_the_scans(rrule: str) -> None:
    for start in STARTS[:3]:
        for hours in (1, 24, 7 * 24, 28 * 24, 29 * 24, 358 * 24, 366 * 24):
            series = _series(rrule, start, timedelta(hours=hours))
            gap = shortest_gap(series)
            assert overlaps_itself(series) == (gap is not None and series.duration > gap)


def test_a_floored_series_costs_one_period_and_one_with_rdates_is_scanned() -> None:
    spent: list[int] = []
    yearly = _series("FREQ=YEARLY", datetime(1900, 1, 1, 9), timedelta(hours=1))
    assert not overlaps_itself(yearly, spend=spent.append)
    assert 0 < sum(spent) < 100
    spent.clear()
    moved = _series(
        "FREQ=YEARLY",
        datetime(1900, 1, 1, 9),
        timedelta(days=2),
        rdates=(datetime(1900, 1, 2, 9),),
    )
    assert overlaps_itself(moved, spend=spent.append)
    assert sum(spent) > 25
