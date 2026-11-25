"""Reminders for tests (plan M10 task 6): the fixture `clock` (a `SettableClock` that
both the write paths, `reminders.CLOCK`, and the firing read), setting and reading
one's reminders through the API, firing every due reminder in the test's session as
the due loop would, and reading a person's reminder notifications."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars import reminder_schedule
from app.modules.calendars.reminder_firing import Fired, fire_next
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.users.models import User
from tests.support.clock import SettableClock

# Three days before the factory's event (Monday 23 November 2026, 10:00 in Berlin).
T0 = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)
FIRST = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)  # that event's start


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> SettableClock:
    at = SettableClock(T0)
    monkeypatch.setattr(reminder_schedule, "CLOCK", at)
    return at


async def put_reminders(
    client: AsyncClient, event_id: object, minutes: list[int], version: int | None = None
) -> Response:
    """Sets one's reminders at the version given, or at the one the caller reads now."""
    if version is None:
        read = await client.get(f"/api/events/{event_id}")
        version = read.json()["version"] if read.status_code == 200 else 0
    return await client.put(
        f"/api/events/{event_id}/reminders", json={"minutes": minutes, "version": version}
    )


async def remind(client: AsyncClient, event_id: object, *minutes: int) -> None:
    r = await put_reminders(client, event_id, list(minutes))
    assert r.status_code == 200, r.text
    assert r.json()["minutes"] == sorted(minutes)


async def my_reminders(client: AsyncClient, event_id: object) -> list[int]:
    r = await client.get(f"/api/events/{event_id}/reminders")
    assert r.status_code == 200, r.text
    found: list[int] = r.json()["minutes"]
    return found


async def fire_due(session: AsyncSession, clock: SettableClock) -> list[Fired]:
    """Every reminder due at the clock's time, fired one by one in the test's session."""
    fired: list[Fired] = []
    while (one := await fire_next(session, clock.now())) is not None:
        fired.append(one)
        assert len(fired) < 1000
    return fired


@dataclass(frozen=True)
class Reminded:
    event_id: object
    occurs_at: datetime


async def reminded(session: AsyncSession, user: User) -> list[Reminded]:
    """The person's reminder notifications, by the occurrence they remind of."""
    stmt = (
        select(Notification)
        .where(
            Notification.user_id == user.id,
            Notification.reason == NotificationReason.EVENT_REMINDER,
        )
        .order_by(Notification.occurs_at, Notification.id)
    )
    rows = (await session.scalars(stmt)).all()
    found = []
    for row in rows:
        assert row.occurs_at is not None
        found.append(Reminded(str(row.calendar_event_id), row.occurs_at))
    return found


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(UTC)


def event_reminder(event: dict[str, Any], when: str) -> Reminded:
    return Reminded(event["id"], at(when))
