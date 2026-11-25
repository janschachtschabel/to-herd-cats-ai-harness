"""Free/busy's occurrence cap is per person (plan M10 task 5, review R5-2 and R5-3):
`expansion.MAX_OCCURRENCES` bounds each person's own occurrences in the window, never a
group's or the query's; a person beyond it is named in `not_computable` (an id, nothing
else) and left out of `people`, and nobody else's answer changes. `expansion.MAX_WORK`
stays the bound of the whole query (`test_freebusy_cost.py`). The free-slot search
lays its slots for the others and names her in `not_considered`. The bounds the routes
name, 50 people and 62 days, hold for people with real events."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars import expansion
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_freebusy import DAY, ask, personal_calendar
from tests.factories_invitations import invite, person
from tests.factories_spaces import MakeSpace

FORTNIGHT = ("2026-11-23T00:00:00Z", "2026-12-07T00:00:00Z")


async def _daily(
    session: AsyncSession, make_client: Any, make_user: MakeUser, times: int, hour: int = 10
) -> Any:
    """A person with `times` daily series from 23 November 2026, each 30 minutes."""
    user = await make_user()
    client = await logged_in(make_client, user)
    own = await personal_calendar(client, session, user)
    for i in range(times):
        await new_event(
            client,
            own,
            rrule="FREQ=DAILY",
            starts_at=f"2026-11-23T{hour + i:02}:00:00+01:00",
            ends_at=f"2026-11-23T{hour + i:02}:30:00+01:00",
        )
    return user


def _code(r: Any) -> tuple[int, str]:
    return r.status_code, r.json()["error"]["code"]


async def _answer(client: AsyncClient, people: list[Any]) -> dict[str, Any]:
    r = await ask(client, people, *FORTNIGHT)
    assert r.status_code == 200, r.text
    found: dict[str, Any] = r.json()
    return found


async def test_one_dense_calendar_leaves_the_others_answered(
    session: AsyncSession, make_client: Any, make_user: MakeUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A cap of 20: the dense person has 28 occurrences in the fortnight (two daily
    series), the two others 14 each, 28 together in one time zone, which a shared cap
    would refuse. Asking with or without the dense person answers the same for me."""
    monkeypatch.setattr(expansion, "MAX_OCCURRENCES", 20)
    dense = await _daily(session, make_client, make_user, 2)
    calm = [await _daily(session, make_client, make_user, 1, hour=8 + i) for i in range(2)]
    asker = await logged_in(make_client, await make_user())
    alone = await _answer(asker, calm)
    together = await _answer(asker, [calm[0], dense, calm[1]])
    assert alone["not_computable"] == []
    assert [len(e["busy"]) for e in alone["people"]] == [14, 14]
    assert together["not_computable"] == [str(dense.id)]
    assert together["people"] == alone["people"]


async def test_one_series_beyond_the_cap_makes_its_person_too_dense(
    session: AsyncSession, make_client: Any, make_user: MakeUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A single series with more occurrences than a person may have (14 against a cap of
    10) stops its own expansion; the people it concerns are not computable, an event of
    one occurrence for someone else still answers."""
    monkeypatch.setattr(expansion, "MAX_OCCURRENCES", 10)
    dense = await _daily(session, make_client, make_user, 1)
    other = await make_user()
    other_client = await logged_in(make_client, other)
    await new_event(other_client, await personal_calendar(other_client, session, other))
    asker = await logged_in(make_client, await make_user())
    found = await _answer(asker, [dense, other])
    assert found["not_computable"] == [str(dense.id)]
    assert found["people"] == [
        {
            "person_id": str(other.id),
            "busy": [{"start": "2026-11-23T09:00:00Z", "end": "2026-11-23T10:00:00Z"}],
        }
    ]


async def test_a_dense_person_stays_out_of_the_slots(
    session: AsyncSession, make_client: Any, make_user: MakeUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The free-slot search lays slots for the people it can compute and names the
    others in `not_considered`: the dense person's 10:00 and 11:00 (Berlin) do not
    block, the calm person's 08:00 to 08:30 does; pages say it alike."""
    monkeypatch.setattr(expansion, "MAX_OCCURRENCES", 20)
    dense = await _daily(session, make_client, make_user, 2)
    calm = await _daily(session, make_client, make_user, 1, hour=8)
    asker = await logged_in(make_client, await make_user())
    body = {
        "people": [str(dense.id), str(calm.id)],
        "start": "2026-11-23T06:00:00Z",
        "end": "2026-12-07T00:00:00Z",
        "duration_minutes": 60,
        "time_zone": "Europe/Berlin",
        "hours": {"days": [1], "start": "08:00", "end": "12:00"},
        "limit": 2,
    }
    r = await asker.post("/api/calendar/free-slots", json=body)
    assert r.status_code == 200, r.text
    assert r.json()["not_considered"] == [str(dense.id)]
    assert [s["start"] for s in r.json()["items"]] == [
        "2026-11-23T07:30:00Z",
        "2026-11-23T08:30:00Z",
    ]
    more = await asker.post(
        "/api/calendar/free-slots", json={**body, "cursor": r.json()["next_cursor"]}
    )
    assert more.status_code == 200, more.text
    assert more.json()["not_considered"] == [str(dense.id)]


async def _fifty_with_a_daily_event(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> list[Any]:
    """50 people, each invited to a daily half hour of a team calendar from 1 November
    2026 (twelve different hours in Berlin, 06:00 to 17:00)."""
    organiser = await make_user()
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    people = []
    for i in range(50):
        hour = 6 + i % 12
        event = await new_event(
            client,
            calendar["id"],
            rrule="FREQ=DAILY",
            starts_at=f"2026-11-01T{hour:02}:00:00+01:00",
            ends_at=f"2026-11-01T{hour:02}:30:00+01:00",
        )
        people.append(await make_user())
        await invite(client, event, person(people[-1]))
    return people


async def test_limits_of_fifty_people_and_sixty_two_days(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """The bounds hold for people with real events (review R5-2): 50 people with an
    event a day answer for 62 days (3,100 occurrences in one query, each person's 62
    within her own cap), and so does the free-slot search over the same range."""
    fifty = await _fifty_with_a_daily_event(make_client, make_user, make_space)
    asker = await logged_in(make_client, await make_user())
    longest = ("2026-11-01T00:00:00Z", "2027-01-02T00:00:00Z")
    r = await ask(asker, fifty, *longest)
    assert r.status_code == 200, r.text
    assert r.json()["not_computable"] == []
    assert [len(entry["busy"]) for entry in r.json()["people"]] == [62] * 50
    slots = await asker.post(
        "/api/calendar/free-slots",
        json={
            "people": [str(p.id) for p in fifty],
            "start": longest[0],
            "end": longest[1],
            "duration_minutes": 60,
            "time_zone": "Europe/Berlin",
            "hours": {"days": [1, 2, 3, 4, 5], "start": "06:00", "end": "19:00"},
        },
    )
    assert slots.status_code == 200, slots.text
    assert slots.json()["not_considered"] == []
    # every hour from 06:00 to 17:00 in Berlin is taken to its half: the first free hour is
    # 17:30
    assert slots.json()["items"][0]["start"] == "2026-11-02T16:30:00Z"
    r = await ask(asker, [*fifty, uuid.uuid4()])
    assert _code(r) == (422, "calendar.too_many_people")
    assert _code(await ask(asker, [])) == (422, "calendar.no_people")
    r = await ask(asker, fifty[:1], longest[0], "2027-01-02T00:05:00Z")
    assert _code(r) == (422, "calendar.window_too_long")
    r = await ask(asker, fifty[:1], DAY[1], DAY[0])
    assert _code(r) == (422, "calendar.invalid_window")
    r = await ask(asker, fifty[:1], "2400-01-01T00:00:00Z", "2400-01-02T00:00:00Z")
    assert _code(r) == (422, "calendar.window_out_of_range")
