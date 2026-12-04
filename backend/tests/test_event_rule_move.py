"""A change that moves a series and names no rule moves the rule along (review M10
task 11, R11-6, and its note on R11-1): `scope=all` and "this and the following" from
the first occurrence alike, an `UNTIL` by the wall-time move."""

from datetime import datetime
from typing import Any

from tests.factories import MakeUser
from tests.factories_calendar import window
from tests.factories_spaces import MakeSpace
from tests.test_event_series import _calendar, _ok, _weekly
from tests.test_event_writes import patch

SPAN = ("2026-11-16T00:00:00Z", "2027-06-30T00:00:00Z")
TUESDAY = {"starts_at": "2026-11-24T09:00:00+01:00", "ends_at": "2026-11-24T10:00:00+01:00"}


def _starts(items: list[dict[str, Any]]) -> list[tuple[int, int]]:
    return [
        (datetime.fromisoformat(o["start"]).weekday(), datetime.fromisoformat(o["start"]).hour)
        for o in items
    ]


async def test_all_moves_a_written_out_rule_with_its_start(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, calendar_id = await _calendar(make_client, make_user, make_space)
    made = await _weekly(client, calendar_id, "FREQ=WEEKLY;COUNT=4;BYDAY=MO")
    moved = _ok(await patch(client, made, **TUESDAY))["event"]
    assert moved["rrule"] == "FREQ=WEEKLY;COUNT=4;BYDAY=TU"
    assert _starts(await window(client, *SPAN)) == [(1, 8)] * 4


async def test_following_from_the_first_moves_the_rule_too(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, calendar_id = await _calendar(make_client, make_user, make_space)
    made = await _weekly(client, calendar_id, "FREQ=WEEKLY;UNTIL=20261214T235959Z;BYDAY=MO")
    query = {"scope": "following", "occurrence": "2026-11-23T09:00:00"}
    moved = _ok(await patch(client, made, **TUESDAY, query=query))["event"]
    # four Mondays (23 November to 14 December) become four Tuesdays
    assert moved["rrule"] == "FREQ=WEEKLY;UNTIL=20261215T235959Z;BYDAY=TU"
    assert _starts(await window(client, *SPAN)) == [(1, 8)] * 4


async def test_an_old_part_moved_earlier_does_not_take_back_the_split_day(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, calendar_id = await _calendar(make_client, make_user, make_space)
    made = await _weekly(client, calendar_id, "FREQ=WEEKLY;COUNT=6")
    split = {"scope": "following", "occurrence": "2026-12-14T09:00:00"}
    _ok(await patch(client, made, title="Neu", query=split))
    old = _ok(await client.get(f"/api/events/{made['id']}"))
    assert old["rrule"] == "FREQ=WEEKLY;UNTIL=20261214T075959Z"
    # the old part from 09:00 to 07:00 on the same days: its UNTIL moves two hours
    earlier = {"starts_at": "2026-11-23T07:00:00+01:00", "ends_at": "2026-11-23T08:00:00+01:00"}
    moved = _ok(await patch(client, old, **earlier))["event"]
    assert moved["rrule"] == "FREQ=WEEKLY;UNTIL=20261214T055959Z"
    assert _starts(await window(client, *SPAN)) == [(0, 6)] * 3 + [(0, 8)] * 3


async def test_an_all_day_series_with_an_end_day_can_take_a_time(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, calendar_id = await _calendar(make_client, make_user, make_space)
    r = await client.post(
        f"/api/calendars/{calendar_id}/events",
        json={
            "title": "Termin",
            "all_day": True,
            "first_day": "2026-11-23",
            "last_day": "2026-11-23",
            "rrule": "FREQ=WEEKLY;UNTIL=20261214;BYDAY=MO",
        },
    )
    assert r.status_code == 201, r.text
    timed = {**TUESDAY, "all_day": False, "time_zone": "Europe/Berlin"}
    moved = _ok(await patch(client, r.json(), **timed))["event"]
    # the end day moves with the start and ends at its midnight in Berlin (RC11-2)
    assert moved["rrule"] == "FREQ=WEEKLY;UNTIL=20261215T225959Z;BYDAY=TU"
    assert _starts(await window(client, *SPAN)) == [(1, 8)] * 4
