"""An event's `sequence` (plan M10 task 7b, decision 5; RFC 5545 3.8.7.4): it rises
with every change of when the row happens (start, end, zone, rule, dates, status), on
every write path, and stays with a change of its content alone. New rows start at 0
(an override takes its series' and rises when its own time differs)."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.event_models import CalendarEvent
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_spaces import MakeSpace
from tests.test_event_writes import delete, patch


async def _sequence(session: AsyncSession, event_id: str) -> int:
    found = await session.execute(
        select(CalendarEvent.sequence).where(CalendarEvent.id == uuid.UUID(event_id))
    )
    return int(found.scalar_one())


async def _setup(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> tuple[AsyncClient, str]:
    author = await make_user()
    space = await make_space("team", members=[(author, "moderator")])
    client = await logged_in(make_client, author)
    return client, (await new_calendar(client, space.id, "Team"))["id"]


def _ok(r: Any) -> dict[str, Any]:
    assert r.status_code == 200, r.text
    body: dict[str, Any] = r.json()
    return body


async def test_a_new_event_starts_at_sequence_zero_and_content_keeps_it(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    client, calendar_id = await _setup(make_client, make_user, make_space)
    made = await new_event(client, calendar_id)
    assert await _sequence(session, made["id"]) == 0
    changed = _ok(await patch(client, made, title="Neu", location="Raum 2"))["event"]
    assert await _sequence(session, made["id"]) == 0
    moved = _ok(
        await patch(
            client,
            changed,
            starts_at="2026-11-23T12:00:00+01:00",
            ends_at="2026-11-23T13:00:00+01:00",
        )
    )["event"]
    assert await _sequence(session, made["id"]) == 1
    _ok(await patch(client, moved, status="cancelled"))
    assert await _sequence(session, made["id"]) == 2


async def test_series_writes_raise_the_sequence_of_the_rows_whose_time_changes(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    client, calendar_id = await _setup(make_client, make_user, make_space)
    made = await new_event(client, calendar_id, rrule="FREQ=WEEKLY;COUNT=6")
    # one occurrence deleted: an EXDATE of the series
    r = await delete(client, made, scope="this", occurrence="2026-11-30T10:00:00")
    assert r.status_code == 204, r.text
    assert await _sequence(session, made["id"]) == 1
    series = _ok(await client.get(f"/api/events/{made['id']}"))
    # one occurrence moved: an override that starts above its series' sequence
    override = _ok(
        await patch(
            client,
            series,
            starts_at="2026-12-07T15:00:00+01:00",
            ends_at="2026-12-07T16:00:00+01:00",
            query={"scope": "this", "occurrence": "2026-12-07T10:00:00"},
        )
    )["event"]
    assert await _sequence(session, override["id"]) == 2
    assert await _sequence(session, made["id"]) == 1
    # an override retitled only: no change of its own time
    _ok(await patch(client, override, title="Nur Titel"))
    assert await _sequence(session, override["id"]) == 2
    # this and the following: the old part's rule ends, it rises; the new part is new
    series = _ok(await client.get(f"/api/events/{made['id']}"))
    split = _ok(
        await patch(
            client,
            series,
            title="Später",
            query={"scope": "following", "occurrence": "2026-12-14T10:00:00"},
        )
    )["event"]
    assert await _sequence(session, made["id"]) == 2
    assert await _sequence(session, split["id"]) == 0
