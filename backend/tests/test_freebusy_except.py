"""Free/busy and free slots while changing an event (review M10 task 12a R12a-2): the
question may name the event being changed (`except_event`), and its rows (a series
and its overrides) are left out, but only when the asker sees the event in full
(`sight.of(..., named=False)`: its organiser or an attendee, or a reader of its space
when it is not private; never by admin power). Any other id is ignored without a word:
the answer is the one without it (no error, no oracle)."""

import uuid
from datetime import UTC, datetime
from typing import Any

from httpx import AsyncClient

from app.core.principal import SystemRole
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_freebusy import DAY
from tests.factories_invitations import invite, person
from tests.factories_spaces import MakeSpace

TEN = ("2026-11-23T09:00:00Z", "2026-11-23T10:00:00Z")
MOVED = ("2026-11-24T13:00:00Z", "2026-11-24T14:00:00Z")
TWO_DAYS = ("2026-11-23T00:00:00Z", "2026-11-25T00:00:00Z")


async def _busy(
    client: AsyncClient, people: list[Any], window: tuple[str, str] = DAY, **extra: Any
) -> dict[str, list[tuple[str, str]]]:
    body = {
        "people": [str(p.id) for p in people],
        "start": window[0],
        "end": window[1],
        **extra,
    }
    r = await client.post("/api/calendar/freebusy", json=body)
    assert r.status_code == 200, r.text
    return {
        entry["person_id"]: [
            (b["start"].replace("+00:00", "Z"), b["end"].replace("+00:00", "Z"))
            for b in entry["busy"]
        ]
        for entry in r.json()["people"]
    }


async def _slots(client: AsyncClient, people: list[Any], **extra: Any) -> list[tuple[str, str]]:
    body = {
        "people": [str(p.id) for p in people],
        "start": "2026-11-23T10:00:00+01:00",
        "end": "2026-11-23T12:00:00+01:00",
        "duration_minutes": 60,
        "time_zone": "Europe/Berlin",
        **extra,
    }
    r = await client.post("/api/calendar/free-slots", json=body)
    assert r.status_code == 200, r.text
    return [(_utc(i["start"]), _utc(i["end"])) for i in r.json()["items"]]


def _utc(text: str) -> str:
    return datetime.fromisoformat(text).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


async def test_the_event_being_changed_makes_nobody_busy(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    organiser, lea = await make_user(), await make_user()
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    event = await new_event(client, calendar["id"])
    other = await new_event(
        client,
        calendar["id"],
        starts_at="2026-11-23T11:30:00+01:00",
        ends_at="2026-11-23T12:00:00+01:00",
    )
    await invite(client, event, person(lea))
    await invite(client, other, person(lea))
    second = ("2026-11-23T10:30:00Z", "2026-11-23T11:00:00Z")
    assert await _busy(client, [organiser, lea]) == {
        str(organiser.id): [TEN, second],
        str(lea.id): [TEN, second],
    }
    # Only the named event is left out; the other one still counts.
    assert await _busy(client, [organiser, lea], except_event=event["id"]) == {
        str(organiser.id): [second],
        str(lea.id): [second],
    }
    assert await _slots(client, [organiser, lea]) == []
    assert await _slots(client, [organiser, lea], except_event=event["id"]) == [TEN]


async def test_a_series_is_left_out_with_its_overrides(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    organiser = await make_user()
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    series = await new_event(client, calendar["id"], rrule="FREQ=DAILY;COUNT=2")
    version = (await client.get(f"/api/events/{series['id']}")).json()["version"]
    r = await client.patch(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": "2026-11-24T10:00:00"},
        json={
            "version": version,
            "starts_at": "2026-11-24T14:00:00+01:00",
            "ends_at": "2026-11-24T15:00:00+01:00",
        },
    )
    assert r.status_code == 200, r.text
    override = r.json()["event"]
    assert await _busy(client, [organiser], TWO_DAYS) == {str(organiser.id): [TEN, MOVED]}
    assert await _busy(client, [organiser], TWO_DAYS, except_event=series["id"]) == {
        str(organiser.id): []
    }
    # Naming the override leaves out that occurrence alone (the series' slot it took
    # stays free, as it was).
    assert await _busy(client, [organiser], TWO_DAYS, except_event=override["id"]) == {
        str(organiser.id): [TEN]
    }


async def test_a_reader_of_a_team_event_may_leave_it_out(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """Not private: whoever reads its space sees it in full, so she may ask without it."""
    organiser, reader = await make_user(), await make_user()
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator"), (reader, "viewer")])
    calendar = await new_calendar(client, team.id, "Team")
    event = await new_event(client, calendar["id"])
    reader_client = await logged_in(make_client, reader)
    assert await _busy(reader_client, [organiser], except_event=event["id"]) == {
        str(organiser.id): []
    }


async def test_an_id_the_asker_cannot_see_in_full_is_ignored(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """An outsider, an admin of no member space (no admin power on this path) and an
    unknown id all get the answer without it."""
    organiser = await make_user()
    outsider, admin = await make_user(), await make_user(SystemRole.ADMIN)
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    event = await new_event(client, calendar["id"])
    expected = {str(organiser.id): [TEN]}
    for asker in (outsider, admin):
        asker_client = await logged_in(make_client, asker)
        assert await _busy(asker_client, [organiser], except_event=event["id"]) == expected
        assert await _slots(asker_client, [organiser], except_event=event["id"]) == [
            ("2026-11-23T10:00:00Z", "2026-11-23T11:00:00Z")
        ]
    assert await _busy(client, [organiser], except_event=str(uuid.uuid4())) == expected


async def test_one_occurrence_of_a_series_is_left_out_alone(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """`except_occurrence` (re-check RC12a-1): with the series named, only the
    occurrence at that wall time is left out (and an override standing for it); the
    series' other occurrences stay busy, in the slot search too."""
    organiser = await make_user()
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    series = await new_event(client, calendar["id"], rrule="FREQ=DAILY;COUNT=3")
    window = ("2026-11-23T00:00:00Z", "2026-11-26T00:00:00Z")
    tuesday = ("2026-11-24T09:00:00Z", "2026-11-24T10:00:00Z")
    wednesday = ("2026-11-25T09:00:00Z", "2026-11-25T10:00:00Z")
    named = {"except_event": series["id"], "except_occurrence": "2026-11-23T10:00:00"}
    assert await _busy(client, [organiser], window, **named) == {
        str(organiser.id): [tuesday, wednesday]
    }
    assert await _slots(client, [organiser], **named) == [
        TEN,
        ("2026-11-23T10:00:00Z", "2026-11-23T11:00:00Z"),
    ]
    # An override standing for the occurrence named goes with it.
    version = (await client.get(f"/api/events/{series['id']}")).json()["version"]
    r = await client.patch(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": "2026-11-24T10:00:00"},
        json={
            "version": version,
            "starts_at": "2026-11-24T14:00:00+01:00",
            "ends_at": "2026-11-24T15:00:00+01:00",
        },
    )
    assert r.status_code == 200, r.text
    later = {"except_event": series["id"], "except_occurrence": "2026-11-24T10:00:00"}
    assert await _busy(client, [organiser], window, **later) == {
        str(organiser.id): [TEN, wednesday]
    }


async def test_an_occurrence_that_does_not_fit_is_ignored(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """Named without a series it belongs to (a single event, or no event at all), the
    occurrence changes nothing; a malformed one is refused before anything is looked
    up, the same for whoever asks."""
    organiser, outsider = await make_user(), await make_user()
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    single = await new_event(client, calendar["id"])
    occurrence = "2026-11-23T10:00:00"
    assert await _busy(client, [organiser], except_occurrence=occurrence) == {
        str(organiser.id): [TEN]
    }
    assert await _busy(
        client, [organiser], except_event=single["id"], except_occurrence=occurrence
    ) == {str(organiser.id): [TEN]}
    outsider_client = await logged_in(make_client, outsider)
    for asker in (client, outsider_client):
        body = {
            "people": [str(organiser.id)],
            "start": DAY[0],
            "end": DAY[1],
            "except_event": single["id"],
            "except_occurrence": "2026-11-23T10:00:00+01:00",
        }
        r = await asker.post("/api/calendar/freebusy", json=body)
        assert r.status_code == 422, r.text
