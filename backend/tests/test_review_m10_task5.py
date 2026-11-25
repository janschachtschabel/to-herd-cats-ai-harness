"""Review of M10 task 5 (free/busy, free slots): the findings R5-1, R5-2 and R5-4 of
`.superpowers/sdd/m10/review-task-5.md`, each as a test that fails until it is fixed."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_freebusy import ask, busy, personal_calendar
from tests.factories_invitations import invite, person
from tests.factories_spaces import MakeSpace


async def _person_with(
    session: AsyncSession, make_client: Any, make_user: MakeUser, **event: Any
) -> Any:
    user = await make_user()
    client = await logged_in(make_client, user)
    await new_event(client, await personal_calendar(client, session, user), **event)
    return user


async def test_a_narrow_window_does_not_tell_an_events_minute(
    session: AsyncSession, make_client: Any, make_user: MakeUser
) -> None:
    """R5-1: the answer for a window is the rounded answer cut to it. An event from
    09:02 to 09:43 UTC is busy 09:00 to 09:45 for whoever asks for the day, so it is
    busy in [09:00, 09:02) and [09:43, 09:45) for whoever asks for those minutes: else
    nine queries of a minute or less find the start to the second."""
    person = await _person_with(
        session,
        make_client,
        make_user,
        starts_at="2026-11-23T10:02:00+01:00",
        ends_at="2026-11-23T10:43:00+01:00",
    )
    asker = await logged_in(make_client, await make_user())
    day = await busy(asker, [person])
    assert day[str(person.id)] == [("2026-11-23T09:00:00Z", "2026-11-23T09:45:00Z")]
    before = await busy(asker, [person], "2026-11-23T09:00:00Z", "2026-11-23T09:02:00Z")
    after = await busy(asker, [person], "2026-11-23T09:43:00Z", "2026-11-23T09:45:00Z")
    assert before[str(person.id)] == [("2026-11-23T09:00:00Z", "2026-11-23T09:02:00Z")]
    assert after[str(person.id)] == [("2026-11-23T09:43:00Z", "2026-11-23T09:45:00Z")]


async def test_the_free_slot_search_does_not_tell_an_events_minute(
    session: AsyncSession, make_client: Any, make_user: MakeUser
) -> None:
    """R5-1 through the other route: the person is busy from 10:00 UTC as free/busy
    rounds it (the event begins 10:02), so no slot reaches into 10:00 to 10:45, whether the
    search ends at 11:00 or at 10:02, where the event begins."""
    person = await _person_with(
        session,
        make_client,
        make_user,
        starts_at="2026-11-23T11:02:00+01:00",
        ends_at="2026-11-23T11:43:00+01:00",
    )
    asker = await logged_in(make_client, await make_user())
    body = {
        "people": [str(person.id)],
        "start": "2026-11-23T09:55:00Z",
        "duration_minutes": 5,
        "time_zone": "UTC",
    }
    for end in ("2026-11-23T11:00:00Z", "2026-11-23T10:02:00Z"):
        r = await asker.post("/api/calendar/free-slots", json={**body, "end": end})
        assert r.status_code == 200, r.text
        for slot in r.json()["items"]:
            outside = (
                slot["end"] <= "2026-11-23T10:00:00Z" or slot["start"] >= "2026-11-23T10:45:00Z"
            )
            assert outside, (end, slot)


async def test_fifty_people_with_a_daily_event_each_answer_for_sixty_two_days(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """R5-2: the bounds the route names (50 people, 62 days) hold for people with one
    event a day. 34 of them are 2,108 occurrences: over `expansion.MAX_OCCURRENCES`,
    which bounds the query as a whole (per time zone group), so it answers 422
    `calendar.window_too_dense`, and nothing but asking for fewer people or days
    helps."""
    organiser = await make_user()
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    people = []
    for i in range(34):
        hour = 6 + i % 12  # twelve different hours, so the organiser's days stay apart
        event = await new_event(
            client,
            calendar["id"],
            rrule="FREQ=DAILY",
            starts_at=f"2026-11-01T{hour:02}:00:00+01:00",
            ends_at=f"2026-11-01T{hour:02}:30:00+01:00",
        )
        people.append(await make_user())
        await invite(client, event, person(people[-1]))
    asker = await logged_in(make_client, await make_user())
    r = await ask(asker, people, "2026-11-01T00:00:00Z", "2027-01-02T00:00:00Z")
    assert r.status_code == 200, r.text
    assert [len(entry["busy"]) for entry in r.json()["people"]] == [62] * 34


async def test_pages_of_slots_are_the_slots_of_one_long_page(
    session: AsyncSession, make_client: Any, make_user: MakeUser
) -> None:
    """R5-4: a duration off the 5-minute grid (7 minutes) would page into other slots
    than one answer holds (the cursor, the last slot's end, moved up to the grid again),
    so a slot lasts a multiple of 5 minutes (422 `calendar.invalid_duration`); then
    pages are the slots of one long page, from a start off the grid too."""
    person = await make_user()
    asker = await logged_in(make_client, await make_user())
    body = {
        "people": [str(person.id)],
        "start": "2026-11-23T09:03:00Z",
        "end": "2026-11-23T10:00:00Z",
        "duration_minutes": 7,
        "time_zone": "UTC",
    }
    r = await asker.post("/api/calendar/free-slots", json=body)
    assert (r.status_code, r.json()["error"]["code"]) == (422, "calendar.invalid_duration")
    body["duration_minutes"] = 10
    whole = await asker.post("/api/calendar/free-slots", json={**body, "limit": 4})
    assert whole.status_code == 200, whole.text
    assert [s["start"] for s in whole.json()["items"]][:2] == [
        "2026-11-23T09:05:00Z",
        "2026-11-23T09:15:00Z",
    ]
    paged: list[Any] = []
    cursor = None
    for _ in range(2):
        r = await asker.post(
            "/api/calendar/free-slots", json={**body, "limit": 2, "cursor": cursor}
        )
        assert r.status_code == 200, r.text
        paged += r.json()["items"]
        cursor = r.json()["next_cursor"]
    assert paged == whole.json()["items"]
