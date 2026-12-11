"""Re-check of the fix wave of M10 task 11 (`rule_move`, c358f9a): what the moved
rule still gets wrong. Each test fails on c3343cc."""

from datetime import datetime, timedelta
from typing import Any

from app.modules.calendars import recurrence
from app.modules.calendars.recurrence import Series
from app.modules.calendars.recurrence_jump import Counter
from app.modules.calendars.rule_move import moved_rule
from tests.factories import MakeUser
from tests.factories_calendar import new_event, window
from tests.factories_spaces import MakeSpace
from tests.test_event_series import _calendar, _ok
from tests.test_event_writes import patch

BERLIN = "Europe/Berlin"


def _walls(start: datetime, rule: str | None, days: int = 400) -> list[datetime]:
    series = Series(
        start=start, duration=timedelta(hours=1), tzid=BERLIN, all_day=False, rrule=rule
    )
    return list(recurrence.walls(series, start, start + timedelta(days=days), Counter()))


def _moved(rule: str, old: datetime, new: datetime) -> str | None:
    return moved_rule(rule, old, new, old_zone=BERLIN, new_zone=BERLIN)


def _months(walls: list[datetime]) -> list[tuple[int, int]]:
    return [(wall.year, wall.month) for wall in walls]


def test_rc11_1_the_last_day_of_the_month_moved_a_day_on_is_the_first() -> None:
    old, new = datetime(2027, 1, 31, 9), datetime(2027, 2, 1, 9)
    rule = "FREQ=MONTHLY;COUNT=6;BYMONTHDAY=-1"
    # every occurrence a day later: 1 February, 1 March, … (got: BYMONTHDAY=-28, so
    # 1 February, 4 March, 3 April)
    assert _walls(new, _moved(rule, old, new)) == [w + timedelta(days=1) for w in _walls(old, rule)]


def test_rc11_1_the_last_friday_moved_past_the_month_end_stays_monthly() -> None:
    old, new = datetime(2026, 7, 31, 9), datetime(2026, 8, 1, 9)
    rule = "FREQ=MONTHLY;COUNT=6;BYDAY=-1FR"
    moved = _moved(rule, old, new)
    # got: BYDAY=-5SA, months with five Saturdays only (August, October, January, May…)
    assert _months(_walls(new, moved, 1500)) == [(2026, m) for m in (8, 9, 10, 11, 12)] + [
        (2027, 1)
    ], moved


async def test_rc11_1_all_moves_a_last_friday_series_a_day_on_and_keeps_it_monthly(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, calendar_id = await _calendar(make_client, make_user, make_space)
    made = await new_event(
        client,
        calendar_id,
        starts_at="2026-07-31T09:00:00+02:00",
        ends_at="2026-07-31T10:00:00+02:00",
        rrule="FREQ=MONTHLY;BYDAY=-1FR",  # what the form writes for „am letzten Freitag“
    )
    saturday = {"starts_at": "2026-08-01T09:00:00+02:00", "ends_at": "2026-08-01T10:00:00+02:00"}
    _ok(await patch(client, made, **saturday))
    found = await window(client, "2026-08-01T00:00:00Z", "2027-02-01T00:00:00Z")
    assert len(found) == 6, [o["start"] for o in found]  # one a month; got 3


def test_rc11_3_an_until_moved_into_a_clock_gap_takes_no_occurrence_back() -> None:
    # the old part of a split at Sunday 28 March 2027 10:00 (the clocks go on that
    # night): UNTIL one second before. Moved to 03:00 its UNTIL lands on 02:59:59,
    # which is no time that day.
    old, new = datetime(2027, 3, 7, 10), datetime(2027, 3, 7, 3)
    rule = "FREQ=WEEKLY;UNTIL=20270328T075959Z"
    assert _walls(old, rule) == [datetime(2027, 3, d, 10) for d in (7, 14, 21)]
    assert _walls(new, _moved(rule, old, new)) == [datetime(2027, 3, d, 3) for d in (7, 14, 21)]


def test_rc11_4_a_weekly_rule_on_another_day_than_its_start_keeps_its_weeks() -> None:
    # a start that is no rule day (an import, an API client): Monday, every second
    # Sunday. A day later the rule's weeks must not change.
    old, new = datetime(2026, 11, 23, 9), datetime(2026, 11, 24, 9)
    rule = "FREQ=WEEKLY;COUNT=5;INTERVAL=2;BYDAY=SU"
    assert _walls(new, _moved(rule, old, new)) == [w + timedelta(days=1) for w in _walls(old, rule)]


async def test_rc11_2_a_series_with_an_end_day_can_become_all_day(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, calendar_id = await _calendar(make_client, make_user, make_space)
    made = await new_event(
        client,
        calendar_id,
        starts_at="2026-11-23T09:00:00+01:00",
        ends_at="2026-11-23T10:00:00+01:00",
        rrule="FREQ=WEEKLY;UNTIL=20261214T225959Z;BYDAY=MO",
    )
    # what the dialog sends since 53c2cfd for „Ganztägig“ with „alle“: no rule
    r = await patch(client, made, all_day=True, first_day="2026-11-23", last_day="2026-11-23")
    assert r.status_code == 200, r.text  # got 422 event.rrule_invalid
    assert r.json()["event"]["rrule"] == "FREQ=WEEKLY;UNTIL=20261214;BYDAY=MO"


async def test_rc11_2_a_series_turned_all_day_on_another_day_repeats_on_that_day(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, calendar_id = await _calendar(make_client, make_user, make_space)
    made = await new_event(
        client,
        calendar_id,
        starts_at="2026-11-23T09:00:00+01:00",
        ends_at="2026-11-23T10:00:00+01:00",
        rrule="FREQ=WEEKLY;COUNT=4;BYDAY=MO",
    )
    tuesday = {"all_day": True, "first_day": "2026-11-24", "last_day": "2026-11-24"}
    moved = _ok(await patch(client, made, **tuesday))["event"]
    assert moved["rrule"] == "FREQ=WEEKLY;COUNT=4;BYDAY=TU"  # got BYDAY=MO
