"""Two browsers complete the setup at once (plan Einrichtungsassistent, decision 8;
review focus 3): over separate connections with real commits, exactly one owner and one
organisation come of it; the other hears 409 `setup.completed`."""

import asyncio
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine

from app.core.config import get_settings
from app.core.db import Database, set_database
from app.modules.orgs.models import Organization
from app.modules.setup import state
from app.modules.setup.repository import SetupRepository
from app.modules.setup.service import SetupService
from app.modules.users.models import User
from app.web.public import create_public_app
from tests.factories_setup import KEY, code_of, settings_with, setup_body
from tests.real_db import _truncate_all

CSRF = {"X-Requested-With": "herd"}


@pytest.fixture
async def empty_db(engine: AsyncEngine, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[Database]:
    """The app's own database on the test database, emptied before and after: a fresh
    installation (nobody, the setup row), committed."""
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr(KEY))
    monkeypatch.setattr(get_settings(), "setup_enabled", True)
    database = Database(get_settings().test_database_url)
    set_database(database)
    await _truncate_all(database.engine)
    state.forget()
    try:
        yield database
    finally:
        set_database(None)
        await _truncate_all(database.engine)
        await database.dispose()
        state.forget()


async def test_two_completions_at_once_make_one_owner(
    empty_db: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with empty_db.session_factory() as session:
        await SetupRepository(session).ensure_row()
        await session.commit()
        code = await code_of(session, settings_with())

    arrived = 0
    both = asyncio.Event()
    check = SetupService.check_code

    async def gathered(self: SetupService, given: str, address: str | None) -> None:
        nonlocal arrived
        arrived += 1
        if arrived == 2:
            both.set()
        await asyncio.wait_for(both.wait(), 10)  # both are past the guard
        await check(self, given, address)

    monkeypatch.setattr(SetupService, "check_code", gathered)
    app = create_public_app()

    def client() -> AsyncClient:
        transport = ASGITransport(app=app, raise_app_exceptions=False)
        return AsyncClient(transport=transport, base_url="http://test", headers=CSRF)

    async with client() as one, client() as two:
        answers = await asyncio.gather(
            one.post("/api/setup", json=setup_body(code, email="eins@example.com")),
            two.post("/api/setup", json=setup_body(code, email="zwei@example.com")),
        )
    assert sorted(a.status_code for a in answers) == [201, 409], [a.text for a in answers]
    (lost,) = [a for a in answers if a.status_code == 409]
    assert lost.json()["error"]["code"] == "setup.completed"
    async with empty_db.session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(User)) == 1
        assert await session.scalar(select(func.count()).select_from(Organization)) == 1
