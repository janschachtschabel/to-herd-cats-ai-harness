"""Free slots as a pure function (plan M10 task 5, decisions 4 and 9): within working
hours in a zone (standard Monday to Friday, 9 to 17), outside every busy time of every
person, laid one after another from the start of each free gap, at most `limit`."""

import uuid
from datetime import UTC, datetime, time, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.intervals import Interval, merged, rounded
from app.modules.calendars.slots import DEFAULT_HOURS, WorkingHours, free_slots
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_freebusy import personal_calendar, set_zone
from tests.factories_invitations import invite, person
from tests.factories_spaces import MakeSpace


def _utc(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(UTC)


def _span(start: str, end: str) -> Interval:
    return Interval(_utc(start), _utc(end))


@pytest.mark.parametrize(
    ("zone", "start", "end", "expected"),
    [
        # Europe/Berlin falls back on Sunday 25 October 2026.
        (
            "Europe/Berlin",
            "2026-10-23T00:00:00+02:00",
            "2026-10-27T00:00:00+01:00",
            [
                ("2026-10-23T07:00Z", "2026-10-23T15:00Z"),
                ("2026-10-26T08:00Z", "2026-10-26T16:00Z"),
            ],
        ),
        # America/New_York falls back on Sunday 1 November 2026.
        (
            "America/New_York",
            "2026-10-30T00:00:00-04:00",
            "2026-11-03T00:00:00-05:00",
            [
                ("2026-10-30T13:00Z", "2026-10-30T21:00Z"),
                ("2026-11-02T14:00Z", "2026-11-02T22:00Z"),
            ],
        ),
        # Australia/Sydney springs forward on Sunday 4 October 2026.
        (
            "Australia/Sydney",
            "2026-10-02T00:00:00+10:00",
            "2026-10-06T00:00:00+11:00",
            [
                ("2026-10-01T23:00Z", "2026-10-02T07:00Z"),
                ("2026-10-04T22:00Z", "2026-10-05T06:00Z"),
            ],
        ),
    ],
)
def test_slots_respect_working_hours_across_a_dst_change(
    zone: str, start: str, end: str, expected: list[tuple[str, str]]
) -> None:
    slots = free_slots(
        {},
        start=_utc(start),
        end=_utc(end),
        duration=timedelta(hours=8),
        hours=DEFAULT_HOURS,
        zone=zone,
    )
    assert slots == [_span(a, b) for a, b in expected]


def test_working_hours_that_begin_in_a_gap_begin_after_it() -> None:
    """Berlin springs forward on Sunday 28 March 2027: 02:00 does not exist that day, so
    hours 02:00 to 04:00 hold one hour (03:00 to 04:00 CEST)."""
    sundays = WorkingHours(days=frozenset({7}), start=time(2), end=time(4))
    common = {
        "start": _utc("2027-03-28T00:00:00+01:00"),
        "end": _utc("2027-03-29T00:00:00+02:00"),
        "hours": sundays,
        "zone": "Europe/Berlin",
    }
    one = free_slots({}, duration=timedelta(hours=1), **common)  # type: ignore[arg-type]
    assert one == [_span("2027-03-28T01:00Z", "2027-03-28T02:00Z")]
    assert free_slots({}, duration=timedelta(hours=2), **common) == []  # type: ignore[arg-type]


def test_slots_are_laid_from_each_gap_and_stop_at_the_limit() -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    busy = {
        a: [_span("2026-11-23T09:00Z", "2026-11-23T10:00Z")],
        b: [_span("2026-11-23T10:30Z", "2026-11-23T11:00Z")],
    }
    slots = free_slots(
        busy,
        start=_utc("2026-11-23T08:10:00Z"),
        end=_utc("2026-11-24T00:00:00Z"),
        duration=timedelta(minutes=30),
        hours=WorkingHours(start=time(8), end=time(12)),
        zone="UTC",
        limit=4,
    )
    assert slots == [
        _span("2026-11-23T08:10Z", "2026-11-23T08:40Z"),
        _span("2026-11-23T10:00Z", "2026-11-23T10:30Z"),
        _span("2026-11-23T11:00Z", "2026-11-23T11:30Z"),
        _span("2026-11-23T11:30Z", "2026-11-23T12:00Z"),
    ]


def test_a_slot_starts_on_the_five_minute_grid() -> None:
    slots = free_slots(
        {uuid.uuid4(): [_span("2026-11-23T08:00Z", "2026-11-23T08:00:01Z")]},
        start=_utc("2026-11-23T07:58:00Z"),
        end=_utc("2026-11-23T10:00:00Z"),
        duration=timedelta(minutes=15),
        hours=WorkingHours(start=time(0), end=time(23, 55)),
        zone="UTC",
        limit=1,
    )
    assert slots == [_span("2026-11-23T08:05Z", "2026-11-23T08:20Z")]


def test_weekends_and_days_outside_the_hours_hold_no_slot() -> None:
    saturday = free_slots(
        {},
        start=_utc("2026-11-28T00:00:00Z"),
        end=_utc("2026-11-30T00:00:00Z"),
        duration=timedelta(minutes=30),
        hours=DEFAULT_HOURS,
        zone="UTC",
    )
    assert saturday == []


def test_intervals_merge_and_round_outward() -> None:
    assert rounded(_span("2026-11-23T10:02:30Z", "2026-11-23T10:43:00Z")) == _span(
        "2026-11-23T10:00Z", "2026-11-23T10:45Z"
    )
    assert rounded(_span("2026-11-23T10:00Z", "2026-11-23T10:45Z")) == _span(
        "2026-11-23T10:00Z", "2026-11-23T10:45Z"
    )
    assert merged(
        [
            _span("2026-11-23T11:00Z", "2026-11-23T12:00Z"),
            _span("2026-11-23T09:00Z", "2026-11-23T10:00Z"),
            _span("2026-11-23T10:00Z", "2026-11-23T10:30Z"),
            _span("2026-11-23T11:30Z", "2026-11-23T11:45Z"),
        ]
    ) == [
        _span("2026-11-23T09:00Z", "2026-11-23T10:30Z"),
        _span("2026-11-23T11:00Z", "2026-11-23T12:00Z"),
    ]


# Through the API: the busy times of the people asked for, from their events.


def _ask(people: list[Any], **fields: Any) -> dict[str, Any]:
    return {
        "people": [str(p.id) for p in people],
        "start": "2026-11-23T00:00:00+01:00",
        "end": "2026-11-28T00:00:00+01:00",
        "duration_minutes": 60,
        "time_zone": "Europe/Berlin",
        **fields,
    }


async def _slots(client: AsyncClient, body: dict[str, Any]) -> tuple[list[Interval], str | None]:
    r = await client.post("/api/calendar/free-slots", json=body)
    assert r.status_code == 200, r.text
    items = [Interval(_utc(i["start"]), _utc(i["end"])) for i in r.json()["items"]]
    return items, r.json()["next_cursor"]


async def test_slots_for_three_people_avoid_every_busy_time(
    session: AsyncSession, make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """Acceptance (c), its core: Monday 23 November 2026 in Berlin (UTC+1) is full but
    for 12:00 to 13:00 and 16:00 to 17:00; Tuesday is free from 10:00."""
    people = [await make_user() for _ in range(4)]
    clients = [await logged_in(make_client, p) for p in people]
    a, b, c, asker = people
    team = await make_space("team", members=[(a, "moderator"), (b, "editor")])
    calendar = await new_calendar(clients[0], team.id, "Team")
    shared = await new_event(
        clients[0],
        calendar["id"],
        starts_at="2026-11-23T09:00:00+01:00",
        ends_at="2026-11-23T10:30:00+01:00",
    )
    await invite(clients[0], shared, person(b), person(c))
    for who, client, start, end in (
        (b, clients[1], "2026-11-23T10:30", "2026-11-23T12:00"),
        (c, clients[2], "2026-11-23T13:00", "2026-11-23T16:00"),
        (a, clients[0], "2026-11-24T09:00", "2026-11-24T10:00"),
    ):
        own = await personal_calendar(client, session, who)
        await new_event(client, own, starts_at=f"{start}:00+01:00", ends_at=f"{end}:00+01:00")
    slots, cursor = await _slots(clients[3], _ask([a, b, c], limit=4))
    assert slots == [
        _span("2026-11-23T11:00Z", "2026-11-23T12:00Z"),
        _span("2026-11-23T15:00Z", "2026-11-23T16:00Z"),
        _span("2026-11-24T09:00Z", "2026-11-24T10:00Z"),
        _span("2026-11-24T10:00Z", "2026-11-24T11:00Z"),
    ]
    r = await clients[3].post(
        "/api/calendar/freebusy",
        json={
            "people": [str(p.id) for p in (a, b, c)],
            "start": _ask([])["start"],
            "end": _ask([])["end"],
        },
    )
    every_busy = [
        Interval(_utc(i["start"]), _utc(i["end"])) for e in r.json()["people"] for i in e["busy"]
    ]
    assert len(every_busy) == 5
    assert not [(s, t) for s in slots for t in every_busy if s.start < t.end and t.start < s.end]
    assert cursor is not None
    more, _ = await _slots(clients[3], _ask([a, b, c], limit=2, cursor=cursor))
    assert more == [
        _span("2026-11-24T11:00Z", "2026-11-24T12:00Z"),
        _span("2026-11-24T12:00Z", "2026-11-24T13:00Z"),
    ]


async def test_slots_use_the_askers_own_zone_and_given_hours(
    make_client: Any, make_user: MakeUser
) -> None:
    other, asker = await make_user(), await make_user()
    client = await logged_in(make_client, asker)
    body = _ask([other], time_zone=None, start="2026-11-23T00:00:00Z", limit=1)
    assert (await _slots(client, body))[0] == [_span("2026-11-23T09:00Z", "2026-11-23T10:00Z")]
    await set_zone(client, "Asia/Tokyo")  # UTC+9
    assert (await _slots(client, body))[0] == [_span("2026-11-23T00:00Z", "2026-11-23T01:00Z")]
    early = {"days": [1], "start": "07:30", "end": "08:30"}
    sunday = {**body, "hours": early, "start": "2026-11-22T00:00:00Z"}
    assert (await _slots(client, sunday))[0] == [_span("2026-11-22T22:30Z", "2026-11-22T23:30Z")]


async def test_wrong_slot_queries_answer_422(make_client: Any, make_user: MakeUser) -> None:
    other, asker = await make_user(), await make_user()
    client = await logged_in(make_client, asker)
    for fields, code in (
        ({"time_zone": "Mars/Olympus"}, "calendar.invalid_time_zone"),
        (
            {"hours": {"days": [1], "start": "17:00", "end": "09:00"}},
            "calendar.invalid_working_hours",
        ),
        ({"end": "2026-11-23T00:30:00+01:00"}, "calendar.invalid_duration"),
        ({"duration_minutes": 62}, "calendar.invalid_duration"),
        ({"cursor": "nonsense"}, "validation_failed"),
    ):
        r = await client.post("/api/calendar/free-slots", json=_ask([other], **fields))
        assert (r.status_code, r.json()["error"]["code"]) == (422, code), fields
