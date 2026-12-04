"""Free/busy cases the review of M10 task 5 checked by hand (R5-7), kept by tests:
overrides with attendees and answers of their own, all-day days at UTC−11 and across a
change of daylight saving time, an agent asked for by someone without `ai.use`, and
windows narrower than the 5-minute grid."""

from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories import MakeUser
from tests.factories_agents import Bench, assign_default
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_freebusy import ask, busy, personal_calendar, set_zone
from tests.factories_invitations import answer, invite, person
from tests.factories_spaces import MakeSpace

THREE_DAYS = ("2026-11-23T00:00:00Z", "2026-11-26T00:00:00Z")


async def _version(client: AsyncClient, event_id: object) -> int:
    version: int = (await client.get(f"/api/events/{event_id}")).json()["version"]
    return version


async def _override(
    client: AsyncClient, series: dict[str, Any], occurrence: str, **fields: Any
) -> dict[str, Any]:
    r = await client.patch(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": occurrence},
        json={"version": await _version(client, series["id"]), **fields},
    )
    assert r.status_code == 200, r.text
    override: dict[str, Any] = r.json()["event"]
    return override


async def test_overrides_count_with_their_own_attendees_and_answers(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """A daily series (10:00 Berlin, 23 to 25 November) with three people: the 24th is
    moved to 14:00, Ada declines it there and Ben is taken off it; the 25th is made
    free. Ada and Ben are busy on the 23rd alone; Cleo and the organiser on the 23rd
    and at the 24th's new time."""
    organiser = await make_user()
    client = await logged_in(make_client, organiser)
    ada, ben, cleo, asker = [await make_user() for _ in range(4)]
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    series = await new_event(client, calendar["id"], rrule="FREQ=DAILY;COUNT=3")
    await invite(client, series, person(ada), person(ben), person(cleo))
    moved = await _override(
        client,
        series,
        "2026-11-24T10:00:00",
        starts_at="2026-11-24T14:00:00+01:00",
        ends_at="2026-11-24T15:00:00+01:00",
    )
    await invite(client, moved, person(ada), person(cleo))
    ada_client = await logged_in(make_client, ada)
    assert (await answer(ada_client, moved["id"], "declined")).status_code == 200
    await _override(client, series, "2026-11-25T10:00:00", busy=False)
    found = await busy(
        await logged_in(make_client, asker), [ada, ben, cleo, organiser], *THREE_DAYS
    )
    first = ("2026-11-23T09:00:00Z", "2026-11-23T10:00:00Z")
    second = ("2026-11-24T13:00:00Z", "2026-11-24T14:00:00Z")
    assert found == {
        str(ada.id): [first],
        str(ben.id): [first],
        str(cleo.id): [first, second],
        str(organiser.id): [first, second],
    }


async def _all_day(
    session: AsyncSession, make_client: Any, make_user: MakeUser, zone: str, day: str
) -> Any:
    user = await make_user()
    client = await logged_in(make_client, user)
    await set_zone(client, zone)
    await new_event(
        client,
        await personal_calendar(client, session, user),
        all_day=True,
        first_day=day,
        last_day=day,
        busy=True,  # an all-day event is free unless it says otherwise
        starts_at=None,
        ends_at=None,
        time_zone=None,
    )
    return user


async def test_all_day_at_utc_minus_eleven_and_across_a_dst_change(
    session: AsyncSession, make_client: Any, make_user: MakeUser
) -> None:
    """Pago Pago (UTC−11) is busy from 11:00 UTC on its day to 11:00 the next, also for
    an hour's window on either side of each edge; Berlin's 29 March 2026 has 23 hours
    (23:00 UTC to 22:00 UTC)."""
    pago = await _all_day(session, make_client, make_user, "Pacific/Pago_Pago", "2026-11-23")
    berlin = await _all_day(session, make_client, make_user, "Europe/Berlin", "2026-03-29")
    asker = await logged_in(make_client, await make_user())
    found = await busy(asker, [pago], "2026-11-22T00:00:00Z", "2026-11-26T00:00:00Z")
    assert found[str(pago.id)] == [("2026-11-23T11:00:00Z", "2026-11-24T11:00:00Z")]
    for since, until, expected in (
        ("2026-11-23T10:00:00Z", "2026-11-23T12:00:00Z", ("2026-11-23T11:00:00Z", None)),
        ("2026-11-24T10:00:00Z", "2026-11-24T12:00:00Z", (None, "2026-11-24T11:00:00Z")),
    ):
        span = (expected[0] or since, expected[1] or until)
        assert (await busy(asker, [pago], since, until))[str(pago.id)] == [span]
    found = await busy(asker, [berlin], "2026-03-28T00:00:00Z", "2026-03-31T00:00:00Z")
    assert found[str(berlin.id)] == [("2026-03-28T23:00:00Z", "2026-03-29T22:00:00Z")]


async def test_without_ai_use_an_agent_asked_for_is_left_out(bench: Bench) -> None:
    alice = bench.people.users["alice"]
    with_ai = await ask(bench.people.bob, [bench.agent.id, alice.id])
    assert [e["person_id"] for e in with_ai.json()["people"]] == [
        str(bench.agent.id),
        str(alice.id),
    ]
    await assign_default(bench.people.admin, None)  # nobody has `ai.use` now
    r = await ask(bench.people.bob, [bench.agent.id, alice.id])
    assert r.status_code == 200, r.text
    assert r.json() == {
        "people": [{"person_id": str(alice.id), "busy": []}],
        "not_computable": [],
    }


async def test_windows_narrower_than_five_minutes(
    session: AsyncSession, make_client: Any, make_user: MakeUser
) -> None:
    """An event from 09:02 to 09:43 UTC is busy 09:00 to 09:45: a window of a minute
    or of three inside those five minutes is busy whole, one after 09:45 free, one of
    a microsecond answers too."""
    user = await make_user()
    client = await logged_in(make_client, user)
    await new_event(
        client,
        await personal_calendar(client, session, user),
        starts_at="2026-11-23T10:02:00+01:00",
        ends_at="2026-11-23T10:43:00+01:00",
    )
    asker = await logged_in(make_client, await make_user())
    for start, end, expected in (
        (
            "2026-11-23T09:00:30Z",
            "2026-11-23T09:01:30Z",
            [("2026-11-23T09:00:30Z", "2026-11-23T09:01:30Z")],
        ),
        (
            "2026-11-23T09:43:00Z",
            "2026-11-23T09:46:00Z",
            [("2026-11-23T09:43:00Z", "2026-11-23T09:45:00Z")],
        ),
        ("2026-11-23T09:45:00Z", "2026-11-23T09:49:00Z", []),
        (
            "2026-11-23T09:01:00Z",
            "2026-11-23T09:01:00.000001Z",
            [("2026-11-23T09:01:00Z", "2026-11-23T09:01:00.000001Z")],
        ),
    ):
        assert (await busy(asker, [user], start, end))[str(user.id)] == expected, start
