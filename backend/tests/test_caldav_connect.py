"""Connecting a CalDAV account through the API (plan M10 task 15, decisions 13 and 18,
I14): the origin found without credentials first, the server checked with her access
before anything is stored (another host to confirm, `sync-collection` required)."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.calendars.sync import providers
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.connectors.models import Connector
from tests.factories_calendar_accounts import ACCOUNTS, Syncing, syncing
from tests.support.caldav_stub import CalDavStub

__all__ = ["syncing"]  # fixtures

DISCOVERY = f"{ACCOUNTS}/caldav/discovery"


@pytest.fixture
def served(syncing: Syncing, caldav_egress: CalDavStub, monkeypatch: pytest.MonkeyPatch) -> Syncing:
    monkeypatch.setitem(providers.PROVIDERS, "caldav", CalDavProvider())
    return syncing


def body(stub: CalDavStub, *origins: str, password: str | None = None) -> dict[str, object]:
    return {
        "provider": "caldav",
        "origins": list(origins or (stub.state.origin,)),
        "username": stub.state.user,
        "password": password or stub.state.password,
    }


async def connectors(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(Connector)) or 0)


async def test_the_caldav_provider_is_served() -> None:
    assert isinstance(providers.PROVIDERS["caldav"], CalDavProvider)


async def test_discovery_finds_the_origin_without_credentials(
    served: Syncing, caldav_egress: CalDavStub
) -> None:
    r = await served.client.post(DISCOVERY, json={"url": caldav_egress.state.url("/")})
    assert r.status_code == 200, r.text
    assert r.json() == {"origin": caldav_egress.state.origin, "redirects": 1}
    assert all("authorization" not in q.headers for q in caldav_egress.state.requests())


async def test_discovery_answers_codes(served: Syncing, caldav_egress: CalDavStub) -> None:
    state = caldav_egress.state
    state.redirects[("dav.test", "/.well-known/caldav")] = state.url("/", "private.test")
    blocked = await served.client.post(DISCOVERY, json={"url": state.url("/")})
    assert (blocked.status_code, blocked.json()["error"]["code"]) == (
        422,
        "calendar_sync.redirect_blocked",
    )
    plain = await served.client.post(DISCOVERY, json={"url": "http://dav.example.com"})
    assert plain.json()["error"]["code"] == "calendar_sync.origin_not_https"


async def test_discovery_needs_calendar_sync(served: Syncing, caldav_egress: CalDavStub) -> None:
    version = (await served.admin_client.get("/api/admin/calendar-settings")).json()["version"]
    await served.admin_client.put(
        "/api/admin/calendar-settings", json={"sync_enabled": False, "version": version}
    )
    r = await served.client.post(DISCOVERY, json={"url": caldav_egress.state.url("/")})
    assert r.status_code == 403
    assert caldav_egress.state.requests() == []


async def test_a_server_without_sync_collection_is_refused_with_a_clear_code(
    served: Syncing, caldav_egress: CalDavStub, session: AsyncSession
) -> None:
    for calendar in caldav_egress.state.calendars.values():
        calendar.sync = False
    before = await connectors(session)
    r = await served.client.post(ACCOUNTS, json=body(caldav_egress))
    assert (r.status_code, r.json()["error"]["code"]) == (
        422,
        "calendar_sync.caldav_no_sync_collection",
    )
    assert (await served.client.get(ACCOUNTS)).json()["items"] == []
    assert await connectors(session) == before


async def test_a_home_on_another_host_is_confirmed_before_connecting(
    served: Syncing, caldav_egress: CalDavStub
) -> None:
    state = caldav_egress.state
    state.switches.home_host = "home.test"
    home = f"https://home.test:{state.port}"
    asked = await served.client.post(ACCOUNTS, json=body(caldav_egress))
    assert asked.status_code == 409
    error = asked.json()["error"]
    assert error["code"] == "calendar_sync.caldav_other_host"
    assert error["details"] == {"hosts": [home]}
    assert "home.test" not in {q.host for q in state.requests()}
    made = await served.client.post(ACCOUNTS, json=body(caldav_egress, state.origin, home))
    assert made.status_code == 201, made.text
    assert made.json()["origins"] == [state.origin, home]


async def test_a_refused_password_is_not_stored(
    served: Syncing, caldav_egress: CalDavStub, session: AsyncSession
) -> None:
    before = await connectors(session)
    r = await served.client.post(ACCOUNTS, json=body(caldav_egress, password="falsch"))
    assert (r.status_code, r.json()["error"]["code"]) == (422, "calendar_sync.not_authorized")
    assert await connectors(session) == before


async def test_a_listed_in_house_server_may_be_plain_http(
    served: Syncing, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Checked before anything is asked: the origin alone (nothing listens there)."""
    plain = {
        "provider": "caldav",
        "origins": ["http://nextcloud.lan"],
        "username": "a",
        "password": "b",
    }
    refused = await served.client.post(ACCOUNTS, json=plain)
    assert refused.json()["error"]["code"] == "calendar_sync.origin_not_https"
    monkeypatch.setattr(get_settings(), "calendar_allowed_hosts", "nextcloud.lan")
    monkeypatch.setitem(providers.PROVIDERS, "caldav", served.fake)  # no server to verify
    made = await served.client.post(ACCOUNTS, json=plain)
    assert made.status_code == 201, made.text
    assert made.json()["origins"] == ["http://nextcloud.lan"]
