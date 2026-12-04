"""A series' rule moves with its start (review M10 task 11, R11-6; plan M10 I5).

`rule_move.moved_rule` by example, and a seeded property: "this and the following"
that only moves the following part's days by n (no rule named) keeps the series'
count, and every occurrence of the part split off lands n days later than it would
have (clock changes in Berlin, New York and Sydney, all-day, COUNT and UNTIL,
weekly rules with an INTERVAL across the week's start)."""

import random
from datetime import UTC, datetime, timedelta

import pytest

from app.modules.calendars import recurrence
from app.modules.calendars.event_times import Times
from app.modules.calendars.recurrence import Series, SeriesInvalid
from app.modules.calendars.recurrence_jump import Counter
from app.modules.calendars.recurrence_rule import WEEKDAYS
from app.modules.calendars.recurrence_series import instant
from app.modules.calendars.rule_move import moved_rule
from app.modules.calendars.series_cut import cut, first_live, round_trips
from app.modules.calendars.series_effect import Effect, times_at
from app.modules.calendars.series_rebase import occurrence_times, rebase

BERLIN = "Europe/Berlin"
MONDAY = datetime(2026, 11, 23, 9)


@pytest.mark.parametrize(
    ("rule", "old", "new", "expected"),
    [
        ("FREQ=WEEKLY;COUNT=7;BYDAY=MO", MONDAY, MONDAY + timedelta(days=1), "BYDAY=TU"),
        (
            "FREQ=WEEKLY;BYDAY=FR,SU",
            datetime(2026, 11, 27, 9),
            datetime(2026, 11, 30, 9),
            "BYDAY=MO,WE",
        ),
        (
            "FREQ=MONTHLY;BYMONTHDAY=31",
            datetime(2026, 12, 31, 9),
            datetime(2027, 1, 1, 9),
            "BYMONTHDAY=1",
        ),
        (
            "FREQ=MONTHLY;BYMONTHDAY=15",
            datetime(2026, 11, 5, 9),
            datetime(2026, 11, 6, 9),
            "BYMONTHDAY=16",
        ),
        ("FREQ=MONTHLY;BYDAY=4MO", MONDAY, MONDAY + timedelta(days=1), "BYDAY=4TU"),
        ("FREQ=MONTHLY;BYDAY=-2MO", MONDAY, MONDAY + timedelta(days=7), "BYDAY=-1MO"),
        (
            "FREQ=YEARLY;BYMONTH=11;BYMONTHDAY=30",
            datetime(2026, 11, 30),
            datetime(2026, 12, 2),
            "BYMONTH=12;BYMONTHDAY=2",
        ),
        (
            "FREQ=WEEKLY;INTERVAL=2;BYDAY=SA,SU",
            datetime(2026, 11, 28, 9),
            datetime(2026, 11, 29, 9),
            "BYDAY=MO,SU;WKST=TU",
        ),
        # what cannot move keeps its days
        (
            "FREQ=MONTHLY;BYDAY=MO,TU;BYSETPOS=-1",
            MONDAY,
            MONDAY + timedelta(days=1),
            "BYDAY=MO,TU;BYSETPOS=-1",
        ),
        (
            "FREQ=MONTHLY;BYMONTHDAY=1,30",
            datetime(2026, 11, 1),
            datetime(2026, 11, 3),
            "BYMONTHDAY=1,30",
        ),
    ],
)
def test_the_days_move_with_the_start(
    rule: str, old: datetime, new: datetime, expected: str
) -> None:
    moved = moved_rule(rule, old, new, old_zone=BERLIN, new_zone=BERLIN) or ""
    assert moved.split(";", 1)[1].endswith(expected), moved


def test_until_moves_on_the_wall_clock_across_a_clock_change() -> None:
    # 10:00 on 22 October (summer) is 08:00 UTC; a week later it is winter: 09:00 UTC.
    rule = "FREQ=DAILY;UNTIL=20261022T080000Z"
    moved = moved_rule(
        rule,
        datetime(2026, 10, 1, 10),
        datetime(2026, 10, 8, 10),
        old_zone=BERLIN,
        new_zone=BERLIN,
    )
    assert moved == "FREQ=DAILY;UNTIL=20261029T090000Z"
    # an hour earlier on the wall, in London (summer time there too: 08:00 UTC)
    assert (
        moved_rule(
            rule,
            datetime(2026, 10, 1, 10),
            datetime(2026, 10, 1, 9),
            old_zone=BERLIN,
            new_zone="Europe/London",
        )
        == "FREQ=DAILY;UNTIL=20261022T080000Z"
    )
    assert moved_rule(
        "FREQ=DAILY;UNTIL=20261130",
        datetime(2026, 11, 2),
        datetime(2026, 11, 4),
        old_zone=None,
        new_zone=None,
    ) == ("FREQ=DAILY;UNTIL=20261202")


def test_an_until_moved_into_a_gap_ends_before_the_gap() -> None:
    # New York, 14 March 2027: 02:00 to 03:00 is no time. 09:15 EDT moved by -6:45
    # is 02:30; the series moves to 03:15, so the last instant before the gap
    # (01:59:59 EST) keeps 14 March out, as before (RC11-3).
    rule = "FREQ=DAILY;UNTIL=20270314T131500Z"
    old, new = datetime(2027, 3, 10, 10), datetime(2027, 3, 10, 3, 15)
    york = "America/New_York"
    assert (
        moved_rule(rule, old, new, old_zone=york, new_zone=york)
        == "FREQ=DAILY;UNTIL=20270314T065959Z"
    )
    # a start before the gap's wall time keeps the instant the gap moves it to
    earlier = datetime(2027, 3, 10, 1, 15)
    moved = moved_rule(
        "FREQ=DAILY;UNTIL=20270314T151500Z", old, earlier, old_zone=york, new_zone=york
    )
    assert moved == "FREQ=DAILY;UNTIL=20270314T073000Z"


@pytest.mark.parametrize(
    ("rule", "old", "new", "zones", "all_day", "expected"),
    [
        # timed to all-day: the UNTIL instant's day in the old zone
        (
            "FREQ=WEEKLY;UNTIL=20261214T225959Z;BYDAY=MO",
            MONDAY,
            datetime(2026, 11, 23),
            (BERLIN, None),
            True,
            "FREQ=WEEKLY;UNTIL=20261214;BYDAY=MO",
        ),
        # … the day before where it ends before the start's time (a part split off)
        (
            "FREQ=WEEKLY;UNTIL=20261214T075959Z;BYDAY=MO",
            MONDAY,
            datetime(2026, 11, 23),
            (BERLIN, None),
            True,
            "FREQ=WEEKLY;UNTIL=20261213;BYDAY=MO",
        ),
        # … and moved by the days as well
        (
            "FREQ=WEEKLY;UNTIL=20261214T225959Z;BYDAY=MO",
            MONDAY,
            datetime(2026, 11, 24),
            (BERLIN, None),
            True,
            "FREQ=WEEKLY;UNTIL=20261215;BYDAY=TU",
        ),
        # all-day to timed: the end of the UNTIL day in the new zone
        (
            "FREQ=WEEKLY;UNTIL=20261214;BYDAY=MO",
            datetime(2026, 11, 23),
            MONDAY,
            (None, BERLIN),
            False,
            "FREQ=WEEKLY;UNTIL=20261214T225959Z;BYDAY=MO",
        ),
        (
            "FREQ=DAILY;UNTIL=20261214",
            datetime(2026, 11, 23),
            datetime(2026, 11, 22, 18),
            (None, "America/New_York"),
            False,
            "FREQ=DAILY;UNTIL=20261214T045959Z",
        ),
    ],
)
def test_until_changes_its_kind_with_the_series(
    rule: str,
    old: datetime,
    new: datetime,
    zones: tuple[str | None, str | None],
    all_day: bool,
    expected: str,
) -> None:
    moved = moved_rule(rule, old, new, old_zone=zones[0], new_zone=zones[1], all_day=all_day)
    assert moved == expected


def test_a_rule_without_a_move_stays() -> None:
    rule = "FREQ=WEEKLY;COUNT=3;BYDAY=MO"
    assert moved_rule(rule, MONDAY, MONDAY, old_zone=BERLIN, new_zone=BERLIN) == rule
    assert moved_rule(None, MONDAY, MONDAY, old_zone=BERLIN, new_zone=BERLIN) is None


# The property.
SEED = 20261125
CASES = 400
ZONES = ("Europe/Berlin", "America/New_York", "Australia/Sydney", None)
CHANGES = (
    datetime(2026, 3, 29),
    datetime(2026, 10, 4),
    datetime(2026, 11, 1),
    datetime(2027, 3, 14),
    datetime(2027, 10, 31),
)


def _probe(start: datetime, tzid: str | None) -> Series:
    return Series(start=start, duration=timedelta(hours=1), tzid=tzid, all_day=tzid is None)


def _rule(rng: random.Random, start: datetime, tzid: str | None) -> str:
    freq = rng.choice(("DAILY", "WEEKLY", "WEEKLY", "WEEKLY", "MONTHLY", "YEARLY"))
    parts = [f"FREQ={freq}"]
    if freq != "YEARLY" and rng.random() < 0.4:
        parts.append(f"INTERVAL={rng.randint(2, 3)}")
    if freq == "WEEKLY" and rng.random() < 0.7:
        days = {start.weekday(), *rng.sample(range(7), rng.randint(0, 2))}
        parts.append("BYDAY=" + ",".join(WEEKDAYS[d] for d in sorted(days)))
    if freq == "MONTHLY" and rng.random() < 0.5:
        parts.append(f"BYMONTHDAY={start.day}")
    if rng.random() < 0.5:
        parts.append(f"COUNT={rng.randint(3, 4 if freq == 'YEARLY' else 30)}")
    else:
        until = instant(_probe(start, tzid), start) + timedelta(days=rng.randint(20, 900))
        if tzid is None:
            parts.append(f"UNTIL={until:%Y%m%d}")
        else:
            parts.append(f"UNTIL={until.astimezone(UTC):%Y%m%dT%H%M%SZ}")
    return ";".join(parts)


def _series(rng: random.Random) -> Series:
    tzid = rng.choice(ZONES)
    day = rng.choice(CHANGES) - timedelta(days=rng.randint(0, 20))
    day = day.replace(day=max(4, min(day.day, 20)))  # room to move a day of the month
    start = day if tzid is None else day.replace(hour=rng.choice((1, 2, 9, 23)), minute=30)
    if not round_trips(_probe(start, tzid), start):
        raise SeriesInvalid("event.invalid_time")
    base = Series(
        start=start,
        duration=timedelta(days=1) if tzid is None else timedelta(hours=1),
        tzid=tzid,
        all_day=tzid is None,
        rrule=_rule(rng, start, tzid),
    )
    walls = _walls(base)[1:30]
    exdates = tuple(rng.sample(walls, min(len(walls) // 3, rng.randint(0, 2))))
    recurrence.check_series(base)
    return Series(**{**{n: getattr(base, n) for n in Series.__slots__}, "exdates": exdates})


def _walls(series: Series) -> list[datetime]:
    lo = series.start - timedelta(days=10)
    return list(recurrence.walls(series, lo, lo + timedelta(days=366 * 6), Counter()))


def _moved(series: Series, part: Series, days: int) -> Series:
    """The part split off with its times moved by `days` and no rule named, as
    `series_split.split` moves it."""
    base = occurrence_times(series, part.start)
    base = Times(
        **{
            **{n: getattr(base, n) for n in Times.__slots__},
            "rrule": part.rrule,
            "rdates": part.rdates,
            "exdates": part.exdates,
        }
    )
    effect = Effect(timedelta(days=days), series.duration, series.tzid, series.all_day)
    return rebase(base, part.start, times_at(effect, part.start), [], "UTC").checked.series


def test_moving_the_following_part_by_days_keeps_the_count_and_the_pattern() -> None:
    rng = random.Random(SEED)
    cases = across = 0
    while cases < CASES:
        try:
            series = _series(rng)
        except SeriesInvalid:
            continue
        live = _walls(series)
        candidates = [w for w in live[1:25] if w != first_live(series)]
        if not candidates:
            continue
        parts = cut(series, rng.choice(candidates))
        days = rng.choice((-3, -2, -1, 1, 2, 3))
        if parts.new is None or not round_trips(parts.new, parts.new.start + timedelta(days)):
            continue
        cases += 1
        moved = _moved(series, parts.new, days)
        context = f"{series} split at {parts.anchor}, moved by {days}: {moved}"
        assert _walls(moved) == [w + timedelta(days) for w in _walls(parts.new)], context
        assert len(_walls(parts.old)) + len(_walls(moved)) == len(live), context
        across += "WKST" in (moved.rrule or "")
    assert across >= 3, across  # the seed reaches weeks that change their start
