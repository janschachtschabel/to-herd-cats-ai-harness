"""A monthly or yearly rule read by weekday or from the month's end keeps its months
when its start moves (re-check M10 task 11, RC11-1).

The rule is re-read from the new start: a start in the last seven days of its month
keeps a form read from the end (`-1XX`, a negative day of the month), any other start
takes the positive form (the n-th weekday, the day), and a fifth weekday is written
`-1XX`. A seeded property: for such rules the moved series has, over the next years,
an occurrence in every month (yearly: every year) where the old one had one, counted
from its own start. A positive day of the month is part of it only where the new
start's day is in every month (≤ 28): `BYMONTHDAY=31` skips months by its nature."""

import calendar
import random
from datetime import datetime, timedelta

import pytest

from app.modules.calendars import recurrence
from app.modules.calendars.recurrence import Series
from app.modules.calendars.recurrence_jump import Counter
from app.modules.calendars.recurrence_rule import WEEKDAYS
from app.modules.calendars.rule_move import moved_rule

BERLIN = "Europe/Berlin"
SEED = 20261126
CASES = 600


def _length(day: datetime) -> int:
    return calendar.monthrange(day.year, day.month)[1]


def _from_end(day: datetime) -> int:
    return _length(day) - day.day + 1


@pytest.mark.parametrize(
    ("rule", "old", "new", "expected"),
    [
        # a start in the month's last week keeps the form read from the end
        ("FREQ=MONTHLY;BYDAY=-1FR", datetime(2026, 7, 31), datetime(2026, 7, 30), "BYDAY=-1TH"),
        ("FREQ=MONTHLY;BYMONTHDAY=-1", datetime(2027, 1, 31), datetime(2027, 1, 29), "=-3"),
        ("FREQ=MONTHLY;BYMONTHDAY=-3", datetime(2027, 1, 29), datetime(2027, 2, 27), "=-2"),
        # any other start takes the positive form
        ("FREQ=MONTHLY;BYDAY=-1FR", datetime(2026, 7, 31), datetime(2026, 8, 1), "BYDAY=1SA"),
        ("FREQ=MONTHLY;BYDAY=-1MO", datetime(2026, 11, 30), datetime(2026, 11, 20), "=3FR"),
        ("FREQ=MONTHLY;BYMONTHDAY=-1", datetime(2027, 1, 31), datetime(2027, 2, 1), "DAY=1"),
        # a fifth weekday is the last one
        ("FREQ=MONTHLY;BYDAY=4MO", datetime(2026, 12, 28), datetime(2026, 12, 29), "=-1TU"),
        ("FREQ=MONTHLY;BYDAY=5TU", datetime(2026, 12, 29), datetime(2026, 12, 30), "=-1WE"),
        ("FREQ=MONTHLY;BYDAY=4FR", datetime(2026, 11, 27), datetime(2026, 11, 26), "=4TH"),
        # a positive form stays positive in the last week (no fifth weekday)
        ("FREQ=MONTHLY;BYMONTHDAY=20", datetime(2026, 11, 20), datetime(2026, 11, 28), "=28"),
        (
            "FREQ=YEARLY;BYMONTH=2;BYDAY=-1SU",
            datetime(2027, 2, 28),
            datetime(2027, 3, 1),
            "BYMONTH=3;BYDAY=1MO",
        ),
    ],
)
def test_a_month_form_is_read_again_from_the_new_start(
    rule: str, old: datetime, new: datetime, expected: str
) -> None:
    moved = moved_rule(rule, old, new, old_zone=BERLIN, new_zone=BERLIN) or ""
    assert not _fifth(moved), moved
    assert moved.endswith(expected), moved


def _fifth(rule: str) -> bool:
    return any(f"{n}{d}" in rule for n in (5, -5) for d in WEEKDAYS)


def _forms(start: datetime, yearly: bool) -> list[str]:
    day = WEEKDAYS[start.weekday()]
    nth = (start.day - 1) // 7 + 1
    forms = [f"BYDAY={nth}{day}"]
    if _from_end(start) <= 7:
        forms += [f"BYDAY=-1{day}", f"BYMONTHDAY=-{_from_end(start)}"]
    if start.day <= 28:
        forms.append(f"BYMONTHDAY={start.day}")
    head = f"FREQ=YEARLY;BYMONTH={start.month}" if yearly else "FREQ=MONTHLY"
    return [f"{head};{form}" for form in forms]


def _walls(start: datetime, rule: str, tzid: str | None, years: int) -> list[datetime]:
    series = Series(
        start=start,
        duration=timedelta(days=1) if tzid is None else timedelta(hours=1),
        tzid=tzid,
        all_day=tzid is None,
        rrule=rule,
    )
    return list(recurrence.walls(series, start, start + timedelta(days=366 * years), Counter()))


def _periods(walls: list[datetime], yearly: bool) -> set[int]:
    return {w.year if yearly else w.year * 12 + w.month for w in walls}


def test_moved_month_forms_keep_every_month_the_old_rule_had() -> None:
    rng = random.Random(SEED)
    cases = from_end = 0
    while cases < CASES:
        yearly = rng.random() < 0.25
        tzid = rng.choice((BERLIN, None))
        day = datetime(2026, 1, 1) + timedelta(days=rng.randint(0, 730))
        old = day if tzid is None else day.replace(hour=rng.choice((9, 12, 18)))
        rule = rng.choice(_forms(old, yearly))
        hours = 0 if tzid is None else rng.randint(-10, 10)
        new = old + timedelta(days=rng.randint(-40, 45), hours=hours)
        if "BYMONTHDAY=" in rule and "=-" not in rule and new.day > 28:
            continue  # a positive day past the 28th skips months by its nature
        cases += 1
        from_end += _from_end(new) <= 7
        moved = moved_rule(rule, old, new, old_zone=tzid, new_zone=tzid)
        assert moved is not None
        # a rule whose day stays is not rewritten (`5XX` named by a client stays)
        assert old.date() == new.date() or not _fifth(moved), moved
        years = 12 if yearly else 5
        before = _walls(old, rule, tzid, years + 1)
        after = _walls(new, moved, tzid, years)
        context = f"{rule} from {old} moved to {new}: {moved}"
        assert after[0] == new, context  # the new start is on its rule
        shift = (
            (new.year - old.year) if yearly else (new.year - old.year) * 12 + new.month - old.month
        )
        end = after[-1].year if yearly else after[-1].year * 12 + after[-1].month
        had = {p + shift for p in _periods(before, yearly) if p + shift <= end}
        assert had <= _periods(after, yearly), context
    assert from_end >= 50, from_end
