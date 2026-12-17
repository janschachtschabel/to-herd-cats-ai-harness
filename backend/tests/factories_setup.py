"""Fixtures of the setup wizard (plan Einrichtungsassistent): a fresh installation on
the test's session (nobody exists, the setup row there, a secret key set)."""

from dataclasses import dataclass

import pytest
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.setup import state
from app.modules.setup.repository import SetupRepository

KEY = "k" * 48

__all__ = ["Fresh", "fresh", "settings_with"]


def settings_with(**fields: object) -> Settings:
    """Settings of a fresh installation: no bootstrap variables, a key, the switch on."""
    base: dict[str, object] = {
        "secret_key": SecretStr(KEY),
        "bootstrap_admin_email": "",
        "bootstrap_admin_password": SecretStr(""),
    }
    return Settings(**(base | fields))  # type: ignore[arg-type]


@dataclass
class Fresh:
    session: AsyncSession
    settings: Settings
    nonce: bytes


@pytest.fixture
async def fresh(session: AsyncSession) -> Fresh:
    state.forget()
    row = await SetupRepository(session).ensure_row()
    return Fresh(session, settings_with(), row.nonce)
