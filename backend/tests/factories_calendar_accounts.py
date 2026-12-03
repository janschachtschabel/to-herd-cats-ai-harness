"""Linked calendars through the API, in the test's session (plan M10 task 13c):
`syncing` switches the organisation's sync on (through the administration), sets the
secret key, serves the provider in memory as `caldav` and logs a member and an admin
in; `connect` and `link` make an account and a link through the routes."""

from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.principal import SystemRole
from app.modules.calendars.sync import providers
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import logged_in
from tests.factories_purposes import sync_on
from tests.support.fake_calendar_provider import FakeCalendarProvider

ACCOUNTS = "/api/calendar/accounts"
LINKS = "/api/calendar/links"
CONFLICTS = "/api/calendar/conflicts"
ORIGIN = "https://dav.example.com"
PASSWORD = "app-passwort-123"


@dataclass
class Syncing:
    person: User
    client: AsyncClient
    admin: User
    admin_client: AsyncClient
    fake: FakeCalendarProvider


@pytest.fixture
async def syncing(
    make_client: Any, make_user: MakeUser, monkeypatch: pytest.MonkeyPatch
) -> Syncing:
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("s" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    fake = FakeCalendarProvider()
    monkeypatch.setitem(providers.PROVIDERS, "caldav", fake)
    admin, person = await make_user(SystemRole.ADMIN), await make_user()
    admin_client = await logged_in(make_client, admin)
    await sync_on(admin_client)
    return Syncing(person, await logged_in(make_client, person), admin, admin_client, fake)


async def connect(client: AsyncClient, *origins: str) -> dict[str, Any]:
    body = {
        "provider": "caldav",
        "origins": list(origins or (ORIGIN,)),
        "username": "anna",
        "password": PASSWORD,
    }
    r = await client.post(ACCOUNTS, json=body)
    assert r.status_code == 201, r.text
    made: dict[str, Any] = r.json()
    return made


async def link(
    client: AsyncClient, account_id: str, remote_id: str, mode: str = "two_way"
) -> dict[str, Any]:
    r = await client.post(
        f"{ACCOUNTS}/{account_id}/links", json={"remote_id": remote_id, "mode": mode}
    )
    assert r.status_code == 201, r.text
    made: dict[str, Any] = r.json()
    return made
