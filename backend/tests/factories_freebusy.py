"""Free/busy for tests (plan M10 task 5): asking, a person's personal calendar, reading
one person's busy times out of an answer, and the clock the query limit counts by."""

from collections.abc import Iterator
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.modules.calendars import freebusy
from app.modules.users.models import User
from tests.factories_calendar import listed
from tests.factories_spaces import personal_space_of
from tests.support.clock import SettableClock

DAY = ("2026-11-23T00:00:00Z", "2026-11-24T00:00:00Z")


async def ask(
    client: AsyncClient, people: list[Any], start: str = DAY[0], end: str = DAY[1]
) -> Response:
    body = {"people": [str(getattr(p, "id", p)) for p in people], "start": start, "end": end}
    return await client.post("/api/calendar/freebusy", json=body)


async def busy(
    client: AsyncClient, people: list[Any], start: str = DAY[0], end: str = DAY[1]
) -> dict[str, list[tuple[str, str]]]:
    """Each person's busy times as (start, end) in UTC, `Z` written out."""
    r = await ask(client, people, start, end)
    assert r.status_code == 200, r.text
    return {
        entry["person_id"]: [(_z(b["start"]), _z(b["end"])) for b in entry["busy"]]
        for entry in r.json()["people"]
    }


def _z(text: str) -> str:
    return text.replace("+00:00", "Z")


async def personal_calendar(client: AsyncClient, session: AsyncSession, user: User) -> str:
    """The id of the person's „Mein Kalender“ (made by her first list call)."""
    own = await personal_space_of(session, user)
    found = [c for c in await listed(client) if c["space_id"] == str(own.id)]
    assert len(found) == 1, found
    calendar_id: str = found[0]["id"]
    return calendar_id


async def set_zone(client: AsyncClient, zone: str) -> None:
    version = (await client.get("/api/auth/me")).json()["user"]["version"]
    r = await client.patch("/api/auth/me", json={"time_zone": zone, "version": version})
    assert r.status_code == 200, r.text


@pytest.fixture
def limit_clock(monkeypatch: pytest.MonkeyPatch) -> Iterator[SettableClock]:
    """The clock the query limit counts by, set to now."""
    clock = SettableClock(utcnow())
    monkeypatch.setattr(freebusy, "LIMIT_CLOCK", clock)
    yield clock
