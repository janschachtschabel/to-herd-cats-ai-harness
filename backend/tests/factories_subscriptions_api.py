"""Subscription helpers for in-session tests (plan M10 task 8b): a team space with a
moderator and a viewer, a subscription made through the API, and a file mirrored into
it in the test's session (what the fetch loop writes after its fetch)."""

from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.calendars import importing
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.ical.reading import parse
from app.modules.calendars.subscription_import import Mirrored, mirror
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.spaces.models import Space
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import logged_in
from tests.factories_spaces import MakeSpace

ADDRESS = "https://ics.test/team/feiertage.ics?token=Geheimnis123"


@dataclass
class Moderated:
    space: Space
    moderator: User
    viewer: User
    client: AsyncClient
    viewer_client: AsyncClient


@pytest.fixture
def subscription_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("s" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)


@pytest.fixture
async def moderated(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, subscription_key: None
) -> Moderated:
    moderator, viewer = await make_user(), await make_user()
    space = await make_space("team", members=[(moderator, "moderator"), (viewer, "viewer")])
    return Moderated(
        space,
        moderator,
        viewer,
        await logged_in(make_client, moderator),
        await logged_in(make_client, viewer),
    )


async def subscribe(
    client: AsyncClient, space_id: object, url: str = ADDRESS, name: str = "Feiertage"
) -> dict[str, Any]:
    r = await client.post(
        f"/api/spaces/{space_id}/calendar-subscriptions", json={"url": url, "name": name}
    )
    assert r.status_code == 201, r.text
    made: dict[str, Any] = r.json()
    return made


async def mirrored(session: AsyncSession, subscription_id: object, data: bytes) -> Mirrored:
    row = await session.get(CalendarSubscription, subscription_id)
    assert row is not None
    parsed = parse(data, default_zone="Europe/Berlin", limit=importing.MAX_EVENTS)
    return await mirror(session, row, parsed)


async def live_rows(session: AsyncSession, calendar_id: object) -> list[CalendarEvent]:
    stmt = (
        select(CalendarEvent)
        .where(CalendarEvent.calendar_id == calendar_id, CalendarEvent.deleted_at.is_(None))
        .order_by(CalendarEvent.uid, CalendarEvent.recurrence_id)
        .execution_options(populate_existing=True)
    )
    return list((await session.scalars(stmt)).all())
