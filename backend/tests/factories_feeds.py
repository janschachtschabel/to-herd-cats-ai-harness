"""Calendar feeds for tests (plan M10 task 8a): the organisation's switch, a feed made
through the API, and a fetch with HTTP Basic (the token as the password)."""

import base64
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_reading_session, get_session
from app.web.public import create_public_app
from tests.app_session import reading_session_override, session_override

FEEDS = "/api/calendar/feeds"
SETTINGS = "/api/admin/calendar-settings"


async def feeds_on(admin: AsyncClient, enabled: bool = True) -> None:
    version = (await admin.get(SETTINGS)).json()["version"]
    r = await admin.put(SETTINGS, json={"feeds_enabled": enabled, "version": version})
    assert r.status_code == 200, r.text


async def new_feed(client: AsyncClient, **body: Any) -> dict[str, Any]:
    r = await client.post(FEEDS, json=body)
    assert r.status_code == 201, r.text
    made: dict[str, Any] = r.json()
    return made


def basic(password: str, user: str = "feed") -> dict[str, str]:
    pair = base64.b64encode(f"{user}:{password}".encode()).decode()
    return {"Authorization": f"Basic {pair}"}


async def fetch(
    client: AsyncClient, feed_id: object, password: str | None, **headers: str
) -> Response:
    """The feed's file; `password` None sends no Authorization header."""
    sent = {**(basic(password) if password is not None else {}), **headers}
    return await client.get(f"{FEEDS}/{feed_id}.ics", headers=sent)


def unfolded(response: Response) -> str:
    return response.content.decode().replace("\r\n ", "")


AddressClient = Callable[[str], Awaitable[AsyncClient]]


@pytest.fixture
async def address_client(session: AsyncSession) -> AsyncIterator[AddressClient]:
    """Anonymous clients that come from the address given (the feed's failure limit
    counts per address), on the test session like `make_client`'s."""
    app = create_public_app()
    app.dependency_overrides[get_session] = session_override(session)
    app.dependency_overrides[get_reading_session] = reading_session_override(session)
    clients: list[AsyncClient] = []

    async def _make(address: str) -> AsyncClient:
        transport = ASGITransport(app=app, raise_app_exceptions=False, client=(address, 50000))
        made = AsyncClient(transport=transport, base_url="http://test")
        clients.append(made)
        return made

    yield _make
    for made in clients:
        await made.aclose()
