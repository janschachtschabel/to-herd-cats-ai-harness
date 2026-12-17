"""The demo load's own session and clients (`runner.py`): a session of the owner's own
(device „Demo-Daten“) whose token stays in the task, ended at its end, and the clients
that speak to this very app through `httpx.ASGITransport` with it."""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

import httpx
from starlette.requests import HTTPConnection
from starlette.types import ASGIApp

from app.core.config import get_settings
from app.core.db import Database
from app.core.security import hash_token
from app.demo.build import Connect
from app.demo.repository import DemoRepository
from app.modules.auth.cookies import session_cookie_name
from app.modules.auth.service import AuthService

DEVICE = "Demo-Daten"
BASE_URL = "https://demo-data"  # https: the session cookie is a secure one
# A connection as the task's clients make them, for the session cookie's name.
_CONNECTION = HTTPConnection(
    {"type": "http", "scheme": "https", "server": ("demo-data", 443), "path": "/", "headers": []}
)


async def open_session(db: Database, org_id: uuid.UUID, owner_id: uuid.UUID) -> str | None:
    """A session of the owner's own for the task (its token stays in the task), or None
    when she is gone or no longer active."""
    async with db.session_factory() as session, session.begin():
        owner = await DemoRepository(session).person(org_id, owner_id)
        if owner is None or not owner.is_active:
            return None
        auth = AuthService(session, get_settings())
        token = await auth.open_session(owner)
        await auth.sessions.note_device(hash_token(token), DEVICE)
    return token


async def end_session(db: Database, token: str) -> None:
    async with db.session_factory() as session, session.begin():
        await AuthService(session, get_settings()).logout(token)


@asynccontextmanager
async def clients(app: ASGIApp, token: str) -> AsyncIterator[tuple[httpx.AsyncClient, Connect]]:
    """The owner's client (her task's session) and `connect` for the people's; all
    closed at the end."""
    opened: list[httpx.AsyncClient] = []
    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 0))

    def make(cookie: str | None = None) -> httpx.AsyncClient:
        headers = {"X-Requested-With": "herd", "User-Agent": "to-herd-cats-ai demo"}
        if cookie is not None:
            headers["Cookie"] = cookie
        client = httpx.AsyncClient(transport=transport, base_url=BASE_URL, headers=headers)
        opened.append(client)
        return client

    async def connect() -> httpx.AsyncClient:
        return make()

    name = session_cookie_name(_CONNECTION, get_settings())
    try:
        yield make(f"{name}={token}"), connect
    finally:
        for client in opened:
            with suppress(Exception):
                await client.aclose()
