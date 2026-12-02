"""A time written as an instant (`...Z`, no zone) over a stored row (review M10a,
ruling B-2): read alone, a single event's UTC start takes the calendar's zone (Task 7a
ruling 7); written over a stored row it keeps that row's zone, whether its instants
stayed (nothing changes) or moved (the row moves, its zone stays). An override so too."""

from typing import Any

import pytest
from httpx import AsyncClient

from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_ical import export_ics, ics, import_ics
from tests.factories_spaces import MakeSpace
from tests.test_event_writes import patch


def _utc_event(uid: str, start: str, end: str, *lines: str) -> str:
    body = [
        "BEGIN:VEVENT",
        f"UID:{uid}",
        "DTSTAMP:20261101T000000Z",
        f"DTSTART:{start}",
        f"DTEND:{end}",
        *lines,
        "END:VEVENT",
    ]
    return "\r\n".join(body) + "\r\n"


@pytest.fixture
async def berlin(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> tuple[AsyncClient, str]:
    moderator = await make_user()
    space = await make_space("team", members=[(moderator, "moderator")])
    client = await logged_in(make_client, moderator)
    calendar = await new_calendar(client, space.id, "Team", time_zone="Europe/Berlin")
    return client, calendar["id"]


async def test_a_new_event_from_a_utc_start_takes_the_calendars_zone(
    berlin: tuple[AsyncClient, str],
) -> None:
    client, calendar_id = berlin
    file = ics(_utc_event("neu@example.com", "20261210T090000Z", "20261210T100000Z"))
    result = await import_ics(client, calendar_id, file)
    assert result["created"] == 1
    exported = (await export_ics(client, calendar_id)).decode()
    assert "DTSTART;TZID=Europe/Berlin:20261210T100000" in exported


async def test_a_moved_utc_time_over_a_stored_row_keeps_its_zone(
    berlin: tuple[AsyncClient, str],
) -> None:
    client, calendar_id = berlin
    event = await new_event(
        client,
        calendar_id,
        title="Abstimmung",
        starts_at="2026-12-10T09:00:00Z",
        ends_at="2026-12-10T10:00:00Z",
        time_zone="America/New_York",
    )
    uid = (await client.get(f"/api/events/{event['id']}")).json()["uid"]
    file = ics(_utc_event(uid, "20261210T110000Z", "20261210T120000Z", "SUMMARY:Abstimmung"))

    result = await import_ics(client, calendar_id, file)

    after = (await client.get(f"/api/events/{event['id']}")).json()
    assert result["updated"] == 1
    assert (after["starts_at"], after["ends_at"]) == (
        "2026-12-10T11:00:00Z",
        "2026-12-10T12:00:00Z",
    )
    assert after["time_zone"] == "America/New_York"


async def test_an_override_kept_in_utc_reads_back_unchanged(
    berlin: tuple[AsyncClient, str],
) -> None:
    client, calendar_id = berlin
    series = await new_event(
        client,
        calendar_id,
        title="Runde",
        starts_at="2026-12-07T09:00:00Z",
        ends_at="2026-12-07T10:00:00Z",
        time_zone="Europe/Berlin",
        rrule="FREQ=WEEKLY;COUNT=3",
    )
    moved = await patch(
        client,
        series,
        query={"scope": "this", "occurrence": "2026-12-14T10:00:00"},
        starts_at="2026-12-14T12:00:00Z",
        ends_at="2026-12-14T13:00:00Z",
        time_zone="UTC",
    )
    assert moved.status_code == 200, moved.text
    before = (await client.get(f"/api/events/{series['id']}")).json()

    result = await import_ics(client, calendar_id, await export_ics(client, calendar_id))

    after = (await client.get(f"/api/events/{series['id']}")).json()
    assert (result["updated"], result["unchanged"]) == (0, 1)
    assert after["version"] == before["version"]


async def test_an_override_exported_alone_in_utc_reads_back_unchanged(
    berlin: tuple[AsyncClient, str],
) -> None:
    """One override's own `.ics` is a detached instance (`import_instances`): over the
    stored override its UTC start keeps the override's zone too."""
    client, calendar_id = berlin
    series = await new_event(
        client,
        calendar_id,
        title="Runde",
        starts_at="2026-12-07T09:00:00Z",
        ends_at="2026-12-07T10:00:00Z",
        time_zone="Europe/Berlin",
        rrule="FREQ=WEEKLY;COUNT=3",
    )
    moved = await patch(
        client,
        series,
        query={"scope": "this", "occurrence": "2026-12-14T10:00:00"},
        starts_at="2026-12-14T12:00:00Z",
        ends_at="2026-12-14T13:00:00Z",
        time_zone="UTC",
    )
    override = moved.json()["event"]
    assert override["series_id"] == series["id"], override
    alone = (await client.get(f"/api/events/{override['id']}.ics")).content
    assert b"DTSTART:20261214T120000Z" in alone

    result = await import_ics(client, calendar_id, alone)

    after = (await client.get(f"/api/events/{override['id']}")).json()
    assert (result["updated"], result["unchanged"]) == (0, 1)
    assert (after["time_zone"], after["version"]) == ("UTC", override["version"])
