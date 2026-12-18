"""A start before the wizard's migration (reviews SB-4 and SU-1): an API process may
start before the migration ran (the chart's bundled PostgreSQL, where the migrate job is
no hook). It must not fail on a missing table, and it must reach, without a restart, the
state a start after the migration reaches:

- people exist: closed, nothing made, one warning `setup.not_migrated` (the migration
  sets the mark);
- nobody, `app_user` there, HERD_BOOTSTRAP_* set: the owner is made at once, as before
  this release (the migration sets the mark, as people exist);
- otherwise the process waits: closed while a table is missing, and judged afresh by the
  setup routes once the tables exist (the env bootstrap, the wizard opened and its code
  printed once), never by an ordinary request."""

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.orgs.service import ensure_bootstrap, found_installation
from app.modules.setup import catch_up, state
from app.modules.setup.state import Standing
from app.modules.users.models import User
from tests.factories import MakeUser, login
from tests.factories_setup import Fresh, settings_with
from tests.test_setup_state import ENV

CSRF = {"X-Requested-With": "herd"}


async def _people(session: AsyncSession) -> int:
    return await session.scalar(select(func.count()).select_from(User)) or 0


def _warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]


def _setup_lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return [line for line in capsys.readouterr().out.splitlines() if line.startswith("setup:")]


async def _hide(session: AsyncSession, *tables: str) -> None:
    for table in tables:
        await session.execute(text(f"ALTER TABLE {table} RENAME TO {table}_not_yet"))


async def _migrate(session: AsyncSession, *tables: str) -> None:
    for table in tables:
        await session.execute(text(f"ALTER TABLE {table}_not_yet RENAME TO {table}"))


@pytest.mark.parametrize("env", [True, False])
async def test_with_people_a_start_before_the_migration_is_closed_and_makes_nothing(
    fresh: Fresh,
    make_user: MakeUser,
    client: AsyncClient,
    caplog: pytest.LogCaptureFixture,
    env: bool,
) -> None:
    session = fresh.session
    await make_user(email="alt@example.com")
    await _hide(session, "installation_setup")
    settings = settings_with(**ENV) if env else settings_with()
    caplog.clear()
    assert await ensure_bootstrap(session, settings) is Standing.CLOSED
    assert _warnings(caplog) == ["setup.not_migrated"]
    assert "lantern" not in caplog.text and "chefin" not in caplog.text.lower()
    assert await _people(session) == 1
    assert (await client.get("/api/setup/status")).json() == {"open": False}
    await _migrate(session, "installation_setup")
    assert (await client.get("/api/setup/status")).json() == {"open": False}
    assert await _people(session) == 1


async def test_nobody_and_the_variables_make_the_owner_at_once(
    fresh: Fresh, client: AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    """As a start of the release before: the migration then sets the mark."""
    session = fresh.session
    await _hide(session, "installation_setup")
    caplog.clear()
    assert await ensure_bootstrap(session, settings_with(**ENV)) is Standing.CLOSED
    assert _warnings(caplog) == ["setup.not_migrated"]
    owner = await session.scalar(select(User))
    assert owner is not None and owner.email == "chefin@example.com"
    assert not state.waiting()
    await _migrate(session, "installation_setup")
    assert (await client.get("/api/setup/status")).json() == {"open": False}


async def test_nobody_waits_and_the_setup_routes_open_the_wizard_once_migrated(
    fresh: Fresh,
    client: AsyncClient,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    session = fresh.session
    await _hide(session, "installation_setup")
    caplog.clear()
    assert await ensure_bootstrap(session, fresh.settings) is Standing.WAITING
    assert _warnings(caplog) == ["setup.not_migrated"]
    assert state.waiting() and not state.closed_for_good()
    assert (await client.get("/api/setup/status")).json() == {"open": False}
    assert (
        await client.post("/api/setup/code", json={"code": fresh.code}, headers=CSRF)
    ).status_code == 404
    assert _setup_lines(capsys) == []

    await _migrate(session, "installation_setup")
    assert (await client.get("/api/setup/status")).json() == {"open": True}
    lines = _setup_lines(capsys)
    assert len(lines) == 2 and lines[1].endswith(fresh.code)
    assert not state.waiting()
    assert (
        await client.post("/api/setup/code", json={"code": fresh.code}, headers=CSRF)
    ).status_code == 204
    assert (await client.get("/api/setup/status")).json() == {"open": True}
    assert _setup_lines(capsys) == []  # the code once per process, as a start


async def test_an_ordinary_request_judges_nothing(fresh: Fresh, client: AsyncClient) -> None:
    session = fresh.session
    await _hide(session, "installation_setup")
    assert await ensure_bootstrap(session, fresh.settings) is Standing.WAITING
    await _migrate(session, "installation_setup")
    await client.get("/api/auth/me")
    await client.get("/api/maintenance")
    assert state.waiting()


@pytest.fixture
def app_env(monkeypatch: pytest.MonkeyPatch) -> None:
    app_settings = get_settings()
    monkeypatch.setattr(app_settings, "bootstrap_admin_email", ENV["bootstrap_admin_email"])
    monkeypatch.setattr(app_settings, "bootstrap_admin_password", ENV["bootstrap_admin_password"])


async def test_an_empty_database_waits_and_the_variables_make_the_owner_once_migrated(
    fresh: Fresh, client: AsyncClient, app_env: None, capsys: pytest.CaptureFixture[str]
) -> None:
    """No table at all yet: before this release the start ended and the container came
    back after the migration; now it serves (not ready) and catches up."""
    session = fresh.session
    await _hide(session, "installation_setup", "app_user")
    assert await ensure_bootstrap(session, settings_with(**ENV)) is Standing.WAITING
    assert (await client.get("/api/setup/status")).json() == {"open": False}
    await _migrate(session, "installation_setup", "app_user")
    assert (await client.get("/api/setup/status")).json() == {"open": False}
    owner = await session.scalar(select(User))
    assert owner is not None and owner.email == "chefin@example.com"
    assert not state.waiting()
    assert _setup_lines(capsys) == []
    me = await login(client, "chefin@example.com", "lantern-orbit-73-q")
    assert me["user"]["email"] == "chefin@example.com"


async def test_a_guessable_password_caught_up_makes_nobody_and_keeps_waiting(
    fresh: Fresh,
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Review RS-2: a start after the migration would end with exit 4; a process already
    serving makes nobody, logs one error `bootstrap.refused` by its code (never the
    password), and keeps waiting: each later call judges again, and people made
    meanwhile close it."""
    app_settings = get_settings()
    monkeypatch.setattr(app_settings, "bootstrap_admin_email", "chefin@example.com")
    monkeypatch.setattr(app_settings, "bootstrap_admin_password", SecretStr("password1234"))
    session = fresh.session
    await _hide(session, "installation_setup", "app_user")
    assert await ensure_bootstrap(session, app_settings) is Standing.WAITING
    await _migrate(session, "installation_setup", "app_user")
    caplog.clear()
    assert (await client.get("/api/setup/status")).json() == {"open": False}
    answer = await client.post(
        "/api/auth/login",
        json={"email": "chefin@example.com", "password": "password1234"},
        headers=CSRF,
    )
    assert answer.status_code == 401
    assert (await client.get("/api/setup/status")).json() == {"open": False}
    refusals = [r for r in caplog.records if r.getMessage() == "bootstrap.refused"]
    assert [(r.levelname, getattr(r, "reason", None)) for r in refusals] == [
        ("ERROR", "auth.password_common")
    ]
    assert "password1234" not in caplog.text
    assert await _people(session) == 0
    assert state.waiting() and not state.closed_for_good()

    await found_installation(  # e.g. by a process of the release before
        session,
        org_name="Org",
        email="jemand@example.com",
        name="Jemand",
        password="lantern-orbit-73-q",
        marked=False,
    )
    assert (await client.get("/api/setup/status")).json() == {"open": False}
    assert not state.waiting() and state.closed_for_good()
    assert await _people(session) == 1


async def test_an_oidc_start_catches_up_too(
    fresh: Fresh, client: AsyncClient, app_env: None
) -> None:
    """Review RS-1: an OIDC sign-in's start catches up as the password sign-in does."""
    session = fresh.session
    await _hide(session, "installation_setup", "app_user")
    assert await ensure_bootstrap(session, settings_with(**ENV)) is Standing.WAITING
    await _migrate(session, "installation_setup", "app_user")
    answer = await client.get("/api/auth/oidc/nirgends/start")
    assert answer.status_code == 302
    assert await _people(session) == 1
    assert not state.waiting()


async def test_a_sign_in_while_not_waiting_never_catches_up(
    fresh: Fresh, client: AsyncClient, make_user: MakeUser, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review RS-1: once not waiting, the sign-in reads only the in-process flag."""

    async def refuse(*_: object) -> None:
        raise AssertionError("caught up while not waiting")

    monkeypatch.setattr(catch_up, "catch_up", refuse)
    await make_user(email="anna@example.com")
    assert not state.waiting()
    me = await login(client, "anna@example.com")
    assert me["user"]["email"] == "anna@example.com"
    assert (await client.get("/api/auth/oidc/nirgends/start")).status_code == 302
