"""When the setup wizard is open (plan Einrichtungsassistent, decisions 1, 2, 7 and 13;
invariant E2): no person, no mark, a secret key and the switch, all at once; closed is
remembered for good, open read again; the start closes it once someone exists, makes
the first owner from the environment with the mark, or opens it."""

from collections.abc import Iterator

import pytest
from pydantic import SecretStr
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.modules.orgs.models import Organization
from app.modules.orgs.service import ensure_bootstrap
from app.modules.setup import state
from app.modules.setup.models import InstallationSetup
from app.modules.setup.repository import SetupRepository
from app.modules.setup.state import Standing
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_setup import Fresh, settings_with

ENV = {
    "bootstrap_admin_email": "Chefin@Example.com",
    "bootstrap_admin_password": SecretStr("lantern-orbit-73-q"),
}


@pytest.fixture
def statements(session: AsyncSession) -> Iterator[list[str]]:
    sync_conn = session.sync_session.connection()
    seen: list[str] = []

    def _note(conn, cursor, statement, *args) -> None:  # type: ignore[no-untyped-def]
        seen.append(statement)

    event.listen(sync_conn, "before_cursor_execute", _note)
    try:
        yield seen
    finally:
        event.remove(sync_conn, "before_cursor_execute", _note)


async def _mark(session: AsyncSession) -> InstallationSetup | None:
    return await SetupRepository(session).row()


async def test_open_needs_no_person_no_mark_a_key_and_the_switch(
    fresh: Fresh, make_user: MakeUser
) -> None:
    session, settings = fresh.session, fresh.settings
    assert await state.is_open(session, settings)
    assert not await state.is_open(session, settings_with(setup_enabled=False))
    assert not await state.is_open(session, settings_with(secret_key=None))
    assert await state.is_open(session, settings)  # neither of those was remembered

    async with session.begin_nested() as marked:
        await SetupRepository(session).complete(utcnow())
        assert not await state.is_open(session, settings)
        await marked.rollback()
    state.forget()
    assert await state.is_open(session, settings)

    await make_user(email="eine@example.com")
    assert not await state.is_open(session, settings)


async def test_without_a_secret_key_it_stays_closed(fresh: Fresh) -> None:
    for key in (None, SecretStr("")):
        assert not await state.is_open(fresh.session, settings_with(secret_key=key))
    assert state.unavailable_reason(settings_with(secret_key=None)) == "secret_key_missing"
    assert state.unavailable_reason(settings_with(setup_enabled=False)) == "disabled"
    assert not state.closed_for_good()


async def test_closed_is_remembered_and_open_is_read_again(
    fresh: Fresh, make_user: MakeUser, statements: list[str]
) -> None:
    session, settings = fresh.session, fresh.settings
    assert await state.is_open(session, settings)
    assert await state.is_open(session, settings)
    assert len(statements) == 4  # open: row and people, read again each time
    await make_user(email="eine@example.com")
    assert not await state.is_open(session, settings)
    assert state.closed_for_good()
    statements.clear()
    assert not await state.is_open(session, settings)
    assert statements == []


async def test_without_its_row_it_is_closed_until_the_start_makes_it(
    session: AsyncSession,
) -> None:
    await session.execute(InstallationSetup.__table__.delete())
    settings = settings_with()
    assert not await state.is_open(session, settings)
    assert not state.closed_for_good()
    assert await ensure_bootstrap(session, settings) is Standing.OPEN
    assert await state.is_open(session, settings)


async def test_people_without_the_mark_close_it_and_the_start_sets_it(
    fresh: Fresh, make_user: MakeUser
) -> None:
    """A process of an older release made the owner without the mark (review focus 2)."""
    session, settings = fresh.session, fresh.settings
    await make_user(email="alt@example.com")
    assert not await state.is_open(session, settings)
    row = await _mark(session)
    assert row is not None and row.completed_at is None
    assert await ensure_bootstrap(session, settings) is Standing.CLOSED
    row = await _mark(session)
    assert row is not None and row.completed_at is not None
    first = row.completed_at
    assert await ensure_bootstrap(session, settings) is Standing.CLOSED
    row = await _mark(session)
    assert row is not None and row.completed_at == first  # set once, never moved


async def test_the_env_bootstrap_sets_the_mark_with_the_owner(fresh: Fresh) -> None:
    session = fresh.session
    async with session.begin_nested() as started:
        assert await ensure_bootstrap(session, settings_with(**ENV)) is Standing.CLOSED
        owner = await session.scalar(select(User))
        assert owner is not None and owner.email == "chefin@example.com"
        row = await _mark(session)
        assert row is not None and row.completed_at is not None
        await started.rollback()
    assert await session.scalar(select(func.count()).select_from(User)) == 0
    row = await _mark(session)
    assert row is not None and row.completed_at is None  # one transaction: both go


async def test_a_start_without_credentials_opens_the_wizard(
    fresh: Fresh, caplog: pytest.LogCaptureFixture
) -> None:
    session = fresh.session
    assert await ensure_bootstrap(session, fresh.settings) is Standing.OPEN
    assert await session.scalar(select(func.count()).select_from(User)) == 0
    assert await session.scalar(select(func.count()).select_from(Organization)) == 0
    assert await _mark(session) is not None
    assert "bootstrap.skipped" not in caplog.text
    assert await state.is_open(session, fresh.settings)


@pytest.mark.parametrize(
    ("settings", "reason"),
    [
        ({"setup_enabled": False}, "disabled"),
        ({"secret_key": None}, "secret_key_missing"),
    ],
)
async def test_with_the_switch_off_or_no_key_nothing_opens(
    fresh: Fresh, settings: dict[str, object], reason: str, capsys: pytest.CaptureFixture[str]
) -> None:
    standing = await ensure_bootstrap(fresh.session, settings_with(**settings))
    assert standing is Standing.UNAVAILABLE
    out = capsys.readouterr().out
    assert "setup.unavailable" in out and reason in out and "bootstrap.skipped" in out
    assert await fresh.session.scalar(select(func.count()).select_from(User)) == 0


async def test_a_marked_installation_without_people_makes_nobody(fresh: Fresh) -> None:
    """Invariant E2: once set up, neither the start nor the environment makes an owner,
    even after every person went (a rejected self-registration)."""
    session = fresh.session
    await SetupRepository(session).complete(utcnow())
    assert await ensure_bootstrap(session, settings_with(**ENV)) is Standing.CLOSED
    assert await session.scalar(select(func.count()).select_from(User)) == 0
    assert not await state.is_open(session, fresh.settings)


@pytest.mark.parametrize("env", [True, False])
async def test_a_marked_installation_without_people_says_why_the_variables_do_nothing(
    fresh: Fresh, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str], env: bool
) -> None:
    """Review SB-5: the variables set, nobody made: one warning by code, no value."""
    await SetupRepository(fresh.session).complete(utcnow())
    settings = settings_with(**ENV) if env else settings_with()
    caplog.clear()
    assert await ensure_bootstrap(fresh.session, settings) is Standing.CLOSED
    warned = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert warned == (["setup.closed_without_people"] if env else [])
    said = caplog.text + capsys.readouterr().out
    assert "lantern" not in said and "chefin" not in said.lower()
