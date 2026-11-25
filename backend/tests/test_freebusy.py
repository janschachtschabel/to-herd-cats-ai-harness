"""Free/busy (plan M10 task 5, decision 4): per person, merged busy times without ids
or titles: events in her personal calendars, events she is invited to and did not
decline (unanswered and tentative too) and events she organises; only `busy` ones,
never cancelled ones; tentative events count. Team events make only their attendees
(and organiser) busy. Rounded outward to 5 minutes; all-day events by the person's own
time zone. Anyone with `directory.read` asks (not guests), for at most 50 people and
62 days, at most 60 times in 10 minutes (429 `calendar.freebusy_limited`, counted).
Agents are always free; an id that is no person or agent the asker may find is left
out of the answer."""

import uuid
from datetime import timedelta
from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.modules.calendars.availability_schemas import BusyOut, FreeBusyOut, PersonBusyOut
from app.web.public import create_public_app
from tests.factories import MakeUser
from tests.factories_agents import Bench
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_freebusy import (
    DAY,
    ask,
    busy,
    limit_clock,  # noqa: F401 (a fixture)
    personal_calendar,
    set_zone,
)
from tests.factories_invitations import answer, invite, person
from tests.factories_spaces import MakeSpace
from tests.support.clock import SettableClock
from tests.test_event_writes import delete, patch


def _at(hour: str, end: str) -> dict[str, str]:
    """An event on 23 November 2026 in Berlin (UTC+1), `hour` to `end` wall time."""
    return {
        "starts_at": f"2026-11-23T{hour}:00+01:00",
        "ends_at": f"2026-11-23T{end}:00+01:00",
    }


def _z(hour: str) -> str:
    return f"2026-11-23T{hour}:00Z"


def _code(r: Any) -> tuple[int, str]:
    return r.status_code, r.json()["error"]["code"]


async def _people(make_client: Any, make_user: MakeUser, n: int) -> list[tuple[Any, AsyncClient]]:
    found = []
    for _ in range(n):
        user = await make_user()
        found.append((user, await logged_in(make_client, user)))
    return found


async def test_busy_merges_personal_attending_and_organised_events(
    session: AsyncSession, make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    (p, p_client), (o, o_client), (asker, asker_client) = await _people(make_client, make_user, 3)
    team = await make_space("team", members=[(o, "moderator"), (p, "editor")])
    calendar = await new_calendar(o_client, team.id, "Team")
    await new_event(
        p_client, await personal_calendar(p_client, session, p), **_at("09:00", "10:00")
    )
    invited = await new_event(o_client, calendar["id"], **_at("09:30", "11:00"))
    await invite(o_client, invited, person(p))
    await new_event(p_client, calendar["id"], **_at("13:00", "14:00"))  # she organises it
    await new_event(o_client, calendar["id"], **_at("15:00", "16:00"))  # not hers
    found = await busy(asker_client, [p, o])
    assert found[str(p.id)] == [(_z("08:00"), _z("10:00")), (_z("12:00"), _z("13:00"))]
    assert found[str(o.id)] == [(_z("08:30"), _z("10:00")), (_z("14:00"), _z("15:00"))]


async def test_declined_cancelled_and_free_events_do_not_count(
    session: AsyncSession, make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    (p, p_client), (o, o_client) = await _people(make_client, make_user, 2)
    team = await make_space("team", members=[(o, "moderator")])
    calendar = await new_calendar(o_client, team.id, "Team")
    declined = await new_event(o_client, calendar["id"], **_at("08:00", "09:00"))
    await invite(o_client, declined, person(p))
    assert (await answer(p_client, declined["id"], "declined")).status_code == 200
    own = await personal_calendar(p_client, session, p)
    await new_event(p_client, own, status="cancelled", **_at("10:00", "11:00"))
    await new_event(p_client, own, busy=False, **_at("12:00", "13:00"))
    gone = await new_event(p_client, own, **_at("14:00", "15:00"))
    assert (await delete(p_client, gone)).status_code == 204
    daily = await new_event(p_client, own, rrule="FREQ=DAILY;COUNT=3", **_at("16:00", "17:00"))
    cancelled_once = {"scope": "this", "occurrence": "2026-11-24T16:00:00"}
    r = await patch(p_client, daily, status="cancelled", query=cancelled_once)
    assert r.status_code == 200, r.text
    deleted_once = {"scope": "this", "occurrence": "2026-11-25T16:00:00"}
    assert (await delete(p_client, daily, **deleted_once)).status_code == 204
    found = await busy(o_client, [p], DAY[0], "2026-11-26T00:00:00Z")
    assert found[str(p.id)] == [(_z("15:00"), _z("16:00"))]


async def test_tentative_events_and_unanswered_invitations_count(
    session: AsyncSession, make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    (p, p_client), (o, o_client) = await _people(make_client, make_user, 2)
    team = await make_space("team", members=[(o, "moderator")])
    calendar = await new_calendar(o_client, team.id, "Team")
    await new_event(
        p_client,
        await personal_calendar(p_client, session, p),
        status="tentative",
        **_at("08:00", "09:00"),
    )
    unanswered = await new_event(o_client, calendar["id"], **_at("10:00", "11:00"))
    maybe = await new_event(o_client, calendar["id"], **_at("12:00", "13:00"))
    accepted = await new_event(o_client, calendar["id"], **_at("14:00", "15:00"))
    for event in (unanswered, maybe, accepted):
        await invite(o_client, event, person(p))
    assert (await answer(p_client, maybe["id"], "tentative")).status_code == 200
    assert (await answer(p_client, accepted["id"], "accepted")).status_code == 200
    found = await busy(o_client, [p])
    assert found[str(p.id)] == [
        (_z("07:00"), _z("08:00")),
        (_z("09:00"), _z("10:00")),
        (_z("11:00"), _z("12:00")),
        (_z("13:00"), _z("14:00")),
    ]


async def test_busy_never_carries_ids_or_titles(
    session: AsyncSession, make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    (p, p_client), (o, o_client) = await _people(make_client, make_user, 2)
    made = await new_event(
        p_client,
        await personal_calendar(p_client, session, p),
        title="Titel-Spur",
        location="Ort-Spur",
        **_at("09:00", "10:00"),
    )
    r = await ask(o_client, [p])
    assert r.status_code == 200, r.text
    body = r.json()
    assert set(body) == {"people"}
    assert [set(entry) for entry in body["people"]] == [{"person_id", "busy"}]
    assert [set(b) for b in body["people"][0]["busy"]] == [{"start", "end"}]
    for trace in ("Titel-Spur", "Ort-Spur", made["id"], made["calendar_id"], made["uid"]):
        assert trace not in r.text
    assert set(FreeBusyOut.model_fields) == {"people"}
    assert set(PersonBusyOut.model_fields) == {"person_id", "busy"}
    assert set(BusyOut.model_fields) == {"start", "end"}
    schemas = create_public_app().openapi()["components"]["schemas"]
    assert set(schemas["BusyOut"]["properties"]) == {"start", "end"}
    assert set(schemas["PersonBusyOut"]["properties"]) == {"person_id", "busy"}


async def test_busy_times_are_rounded_to_five_minutes(
    session: AsyncSession, make_client: Any, make_user: MakeUser
) -> None:
    (p, p_client), (o, o_client) = await _people(make_client, make_user, 2)
    own = await personal_calendar(p_client, session, p)
    await new_event(p_client, own, **_at("10:02", "10:43"))
    await new_event(p_client, own, **_at("10:47", "10:48"))  # joins the first once rounded
    await new_event(p_client, own, **_at("12:00", "12:01"))
    found = await busy(o_client, [p])
    assert found[str(p.id)] == [(_z("09:00"), _z("09:50")), (_z("11:00"), _z("11:05"))]


def _limited() -> float:
    return REGISTRY.get_sample_value("herd_calendar_freebusy_limited_total") or 0.0


async def test_asking_too_often_answers_429(
    make_client: Any,
    make_user: MakeUser,
    limit_clock: SettableClock,  # noqa: F811
) -> None:
    (p, _), (asker, asker_client), (other, other_client) = await _people(make_client, make_user, 3)
    before = _limited()
    for i in range(60):
        if i % 2:
            assert (await ask(asker_client, [p])).status_code == 200
        else:
            r = await asker_client.post("/api/calendar/free-slots", json=_slots_body([p]))
            assert r.status_code == 200, r.text
        limit_clock.advance(timedelta(seconds=5))
    refused = await ask(asker_client, [p])
    assert _code(refused) == (429, "calendar.freebusy_limited")
    assert int(refused.headers["retry-after"]) == 600 - 60 * 5
    slots = await asker_client.post("/api/calendar/free-slots", json=_slots_body([p]))
    assert _code(slots) == (429, "calendar.freebusy_limited")
    assert _limited() == before + 2
    assert (await ask(other_client, [p])).status_code == 200  # her own count
    limit_clock.advance(timedelta(minutes=5, seconds=1))
    assert (await ask(asker_client, [p])).status_code == 200


def _slots_body(people: list[Any]) -> dict[str, Any]:
    return {
        "people": [str(p.id) for p in people],
        "start": DAY[0],
        "end": DAY[1],
        "duration_minutes": 30,
    }


async def test_team_events_make_only_attendees_busy(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    people = await _people(make_client, make_user, 4)
    (o, o_client), (attendee, _), (member, _), (asker, asker_client) = people
    team = await make_space(
        "team", members=[(o, "moderator"), (attendee, "editor"), (member, "editor")]
    )
    calendar = await new_calendar(o_client, team.id, "Team")
    event = await new_event(o_client, calendar["id"], **_at("09:00", "10:00"))
    await invite(o_client, event, person(attendee))
    found = await busy(asker_client, [o, attendee, member])
    assert found == {
        str(o.id): [(_z("08:00"), _z("09:00"))],
        str(attendee.id): [(_z("08:00"), _z("09:00"))],
        str(member.id): [],
    }


async def test_all_day_busy_uses_the_persons_time_zone(
    session: AsyncSession, make_client: Any, make_user: MakeUser
) -> None:
    (berlin, b_client), (tonga, t_client), (utc, u_client), (asker, a_client) = await _people(
        make_client, make_user, 4
    )
    await set_zone(b_client, "Europe/Berlin")
    await set_zone(t_client, "Pacific/Tongatapu")  # UTC+13
    for user, client in ((berlin, b_client), (tonga, t_client), (utc, u_client)):
        own = await personal_calendar(client, session, user)
        await new_event(
            client,
            own,
            all_day=True,
            first_day="2026-11-23",
            last_day="2026-11-23",
            busy=True,
            starts_at=None,
            ends_at=None,
            time_zone=None,
        )
    found = await busy(
        a_client, [berlin, tonga, utc], "2026-11-22T00:00:00Z", "2026-11-25T00:00:00Z"
    )
    assert found == {
        str(berlin.id): [("2026-11-22T23:00:00Z", "2026-11-23T23:00:00Z")],
        str(tonga.id): [("2026-11-22T11:00:00Z", "2026-11-23T11:00:00Z")],
        str(utc.id): [("2026-11-23T00:00:00Z", "2026-11-24T00:00:00Z")],
    }


async def test_guests_cannot_ask(guest_client: AsyncClient, member: Any) -> None:
    assert _code(await ask(guest_client, [member])) == (403, "auth.permission_denied")
    r = await guest_client.post("/api/calendar/free-slots", json=_slots_body([member]))
    assert _code(r) == (403, "auth.permission_denied")


async def test_limits_of_fifty_people_and_sixty_two_days(member_client: AsyncClient) -> None:
    fifty = [uuid.uuid4() for _ in range(50)]
    assert (await ask(member_client, fifty)).status_code == 200
    r = await ask(member_client, [*fifty, uuid.uuid4()])
    assert _code(r) == (422, "calendar.too_many_people")
    assert _code(await ask(member_client, [])) == (422, "calendar.no_people")
    longest = await ask(member_client, fifty[:1], "2026-11-01T00:00:00Z", "2027-01-02T00:00:00Z")
    assert longest.status_code == 200, longest.text
    r = await ask(member_client, fifty[:1], "2026-11-01T00:00:00Z", "2027-01-02T00:05:00Z")
    assert _code(r) == (422, "calendar.window_too_long")
    r = await ask(member_client, fifty[:1], DAY[1], DAY[0])
    assert _code(r) == (422, "calendar.invalid_window")
    r = await ask(member_client, fifty[:1], "2400-01-01T00:00:00Z", "2400-01-02T00:00:00Z")
    assert _code(r) == (422, "calendar.window_out_of_range")


async def test_agents_are_free_and_unknown_people_are_left_out(
    bench: Bench, make_client: Any, make_user: MakeUser
) -> None:
    deactivated = await make_user(is_active=False)
    r = await ask(bench.people.alice, [bench.agent.id, deactivated.id, uuid.uuid4()])
    assert r.status_code == 200, r.text
    assert r.json()["people"] == [{"person_id": str(bench.agent.id), "busy": []}]
