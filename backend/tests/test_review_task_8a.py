"""Review of M10 task 8a (feeds): defects proven by failing tests."""

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_database, get_reading_session
from app.modules.calendars.ical import writing
from app.modules.users.models import User
from tests.factories import MakeUser, login
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_feeds import feeds_on, fetch, new_feed, unfolded
from tests.factories_spaces import MakeSpace


async def _attendees(client: AsyncClient, event: dict[str, Any], people: list[User]) -> None:
    current = (await client.get(f"/api/events/{event['id']}")).json()["version"]
    body = {"version": current, "attendees": [{"type": "user", "id": str(p.id)} for p in people]}
    r = await client.put(f"/api/events/{event['id']}/attendees", json=body)
    assert r.status_code == 200, r.text


async def test_my_events_feed_leaves_out_an_occurrence_one_is_no_longer_invited_to(
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_user: MakeUser,
    make_space: MakeSpace,
    make_client: Any,
    client: AsyncClient,
) -> None:
    """R8a-1: "Meine Termine" is what one organises or is invited to. An override of a
    series one attends, from which one was taken off, is not one's event: the window
    with `mine=true` leaves that occurrence out, the feed must too (an EXDATE), also
    when one reads the space."""
    await feeds_on(owner)
    organiser = await make_user()
    team = await make_space("team", members=[(member, "viewer"), (organiser, "moderator")])
    theirs = await logged_in(make_client, organiser)
    calendar = await new_calendar(theirs, team.id, "Team")
    series = await new_event(theirs, calendar["id"], title="Reihe", rrule="FREQ=WEEKLY;COUNT=4")
    await _attendees(theirs, series, [member])
    version = (await theirs.get(f"/api/events/{series['id']}")).json()["version"]
    changed = await theirs.patch(
        f"/api/events/{series['id']}",
        params={"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        json={"title": "Ohne sie", "version": version},
    )
    assert changed.status_code == 200, changed.text
    await _attendees(theirs, changed.json()["event"], [])  # the member is taken off it

    window = await member_client.get(
        "/api/calendar/events",
        params={"from": "2026-11-01T00:00:00Z", "to": "2026-12-31T00:00:00Z", "mine": "true"},
    )
    assert [o["title"] for o in window.json()["items"]] == ["Reihe"] * 3

    feed = await new_feed(member_client)
    got = await fetch(client, feed["id"], feed["secret"])
    assert got.status_code == 200, got.text
    text = unfolded(got)
    assert "SUMMARY:Reihe" in text
    assert "Ohne sie" not in text
    assert "EXDATE;TZID=Europe/Berlin:20261130T100000" in text
    assert text.count("BEGIN:VEVENT") == 1


async def test_a_feed_holds_no_transaction_while_its_last_chunk_is_sent(
    real_db: Any, real_app: Any, make_real_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R8a-2: no transaction (and no pooled connection) is held while the reader reads,
    the last chunk included: the queries that find no further page open one, and
    `END:VCALENDAR` is sent inside it."""
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    await feeds_on(owner)
    member = await make_real_client(csrf=True)
    await login(member, real_db.member_email)
    [mine] = (await member.get("/api/calendars")).json()["items"]
    await new_event(member, mine["id"], title="Termin")
    feed = await new_feed(member, calendar_id=mine["id"])

    reading: list[AsyncSession] = []
    open_at_end: list[bool] = []

    async def _reading() -> Any:
        async with get_database().session_factory() as session:
            reading.append(session)
            try:
                yield session
            finally:
                await session.rollback()

    end = writing.Writer.end

    def _end() -> bytes:
        open_at_end.append(reading[-1].in_transaction())
        return end()

    real_app.dependency_overrides[get_reading_session] = _reading
    monkeypatch.setattr(writing.Writer, "end", staticmethod(_end))
    anonymous = await make_real_client()
    got = await fetch(anonymous, feed["id"], feed["secret"])
    assert got.status_code == 200 and got.content.endswith(b"END:VCALENDAR\r\n")
    assert open_at_end == [False]
