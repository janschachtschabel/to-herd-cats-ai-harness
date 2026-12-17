"""A start before the wizard's migration (review SB-4): an API process may start
before the migration that makes `installation_setup` ran (the chart's bundled
PostgreSQL, where the migrate job is no hook). It must not fail on the missing table:
the wizard counts as closed in that process, nothing is made, one warning by code, and
the status answers closed without asking the database. The next start after the
migration does the rest (the migration sets the mark where people exist)."""

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select, text

from app.modules.orgs.service import ensure_bootstrap
from app.modules.setup import state
from app.modules.setup.state import Standing
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_setup import Fresh, settings_with
from tests.test_setup_state import ENV


@pytest.mark.parametrize("people", [True, False])
@pytest.mark.parametrize("env", [True, False])
async def test_a_start_before_the_migration_is_closed_and_makes_nothing(
    fresh: Fresh,
    make_user: MakeUser,
    client: AsyncClient,
    caplog: pytest.LogCaptureFixture,
    people: bool,
    env: bool,
) -> None:
    session = fresh.session
    if people:
        await make_user(email="alt@example.com")
    await session.execute(text("DROP TABLE installation_setup"))
    settings = settings_with(**ENV) if env else settings_with()
    caplog.clear()
    assert await ensure_bootstrap(session, settings) is Standing.CLOSED
    assert [r.getMessage() for r in caplog.records if r.levelname == "WARNING"] == [
        "setup.not_migrated"
    ]
    assert "lantern" not in caplog.text and "chefin" not in caplog.text.lower()
    assert await session.scalar(select(func.count()).select_from(User)) == int(people)
    assert not await state.is_open(session, settings)
    assert (await client.get("/api/setup/status")).json() == {"open": False}
