"""Fixtures of the setup wizard (plan Einrichtungsassistent): a fresh installation on
the test's session (nobody exists, the setup row there, a secret key set, also on the
app's settings) and its code."""

from dataclasses import dataclass

import pytest
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.modules.setup import state
from app.modules.setup.code import setup_code
from app.modules.setup.repository import SetupRepository

KEY = "k" * 48
PASSWORD = "lantern-orbit-73-q"

__all__ = ["Fresh", "code_of", "fresh", "settings_with", "setup_body"]


def settings_with(**fields: object) -> Settings:
    """Settings of a fresh installation: no bootstrap variables, a key, the switch on."""
    base: dict[str, object] = {
        "secret_key": SecretStr(KEY),
        "bootstrap_admin_email": "",
        "bootstrap_admin_password": SecretStr(""),
    }
    return Settings(**(base | fields))  # type: ignore[arg-type]


async def code_of(session: AsyncSession, settings: Settings) -> str:
    """The code the start prints for this database and key."""
    row = await SetupRepository(session).row()
    assert row is not None and settings.secret_key is not None
    return setup_code(settings.secret_key.get_secret_value(), row.nonce)


def setup_body(code: str, **fields: object) -> dict[str, object]:
    return {
        "code": code,
        "org_name": "Nordlicht GmbH",
        "name": "Clara Berg",
        "email": "Clara@Example.com",
        "password": PASSWORD,
        "locale": "en",
        "time_zone": "Europe/Berlin",
        **fields,
    }


@dataclass
class Fresh:
    session: AsyncSession
    settings: Settings
    nonce: bytes
    code: str


@pytest.fixture
async def fresh(session: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> Fresh:
    state.forget()
    app_settings = get_settings()
    monkeypatch.setattr(app_settings, "secret_key", SecretStr(KEY))
    monkeypatch.setattr(app_settings, "setup_enabled", True)
    row = await SetupRepository(session).ensure_row()
    settings = settings_with()
    return Fresh(session, settings, row.nonce, await code_of(session, settings))
