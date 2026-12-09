"""Google Drive fixtures (plan M11 task 2): `drive_stub` (the local https stand-in for
the Drive API, reset per test, `tests/support/google_drive_stub.py`) and `drive_egress`
(the egress guard resolving `*.test` to 127.0.0.1, which it may dial, trusting the
Drive and the OAuth stub's certificates, with a secret key for `enc:` tokens), plus
accesses: `fixed_access` (a token as it is, `renew` counted) and `drive_connected` (a
member's Drive connector on the committed test database, its token renewable at the
OAuth stub). Test modules import the fixtures (`__all__`)."""

import ipaddress
import ssl
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.core import egress, secrets
from app.core.config import get_settings
from app.core.egress import Network
from app.core.google_api import GoogleAccess
from app.modules.connectors.models import Connector, Purpose
from app.modules.integrations.models import IntegrationSetting
from app.modules.users.models import User
from tests.factories_integrations import app_of, personal_connector
from tests.factories_mcp import resolve_test_names
from tests.factories_oauth import _oauth_stub, oauth_stub
from tests.real_db import RealDb
from tests.support.google_drive_stub import DriveStub
from tests.support.oauth_stub import Grant, OAuthStub

__all__ = ["_drive_stub", "_oauth_stub", "drive_egress", "drive_stub", "oauth_stub"]

TOKEN = "ya29.drive-access-token-1"
REFRESH = "1//drive-refresh-token"


@pytest.fixture(scope="session")
def _drive_stub() -> Iterator[DriveStub]:
    stub = DriveStub().start()
    yield stub
    stub.stop()


@pytest.fixture
def drive_stub(_drive_stub: DriveStub) -> Iterator[DriveStub]:
    _drive_stub.state.reset()
    yield _drive_stub
    _drive_stub.state.reset()


@pytest.fixture
def drive_egress(
    drive_stub: DriveStub, oauth_stub: OAuthStub, monkeypatch: pytest.MonkeyPatch
) -> DriveStub:
    context = ssl.create_default_context(cafile=str(drive_stub.cert_path))
    context.load_verify_locations(cafile=str(oauth_stub.cert_path))
    network = Network(
        resolver=resolve_test_names,
        ssl_context=context,
        extra_allowed=(ipaddress.ip_network("127.0.0.1/32"),),
    )
    monkeypatch.setattr(egress, "_network", network)
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("d" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    return drive_stub


@dataclass
class Renewals:
    """What `fixed_access` did: how often it was asked to renew."""

    count: int = 0


def fixed_access(
    stub: DriveStub, token: str = TOKEN, *, fresh: str | None = None
) -> tuple[GoogleAccess, Renewals]:
    """An access holding `token`; `renew` counts and, given `fresh`, takes it."""
    held = {"token": token}
    renewals = Renewals()

    async def headers() -> dict[str, str]:
        return {"Authorization": f"Bearer {held['token']}"}

    async def renew() -> None:
        renewals.count += 1
        if fresh is not None:
            held["token"] = fresh

    access = GoogleAccess(uuid.uuid4(), Purpose.DRIVE.value, headers, renew, (stub.origin,))
    return access, renewals


async def drive_connected(
    real_db: RealDb, oauth: OAuthStub, *, token: str = TOKEN, refresh: str | None = REFRESH
) -> uuid.UUID:
    """The member's Drive connector (OAuth, through the organisation's Drive app, its
    token `token`, renewable by `refresh` at the OAuth stub), committed; its id."""
    if refresh is not None:
        oauth.state.refresh[refresh] = Grant(oauth.state.client_id, "", "", "drive", None)
    async with real_db.database.session_factory() as session, session.begin():
        row = await session.get(IntegrationSetting, real_db.org_id)
        if row is None:
            session.add(IntegrationSetting(org_id=real_db.org_id, drive_enabled=True))
        else:
            row.drive_enabled = True
        await session.flush()
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        user = await session.scalar(select(User).where(User.email == real_db.member_email))
        assert owner is not None and user is not None
        client = await app_of(session, owner, oauth, Purpose.DRIVE)
        connector = await personal_connector(session, user, Purpose.DRIVE, client)
        connector.secret_ref = secrets.encrypt(token)
        connector.refresh_token_ref = secrets.encrypt(refresh) if refresh else None
        connector.token_expires_at = datetime.now(UTC) + timedelta(hours=1)
        await session.flush()
        return connector.id


async def connector_of(real_db: RealDb, connector_id: uuid.UUID) -> Connector:
    async with real_db.database.session_factory() as session:
        found = await session.get(Connector, connector_id)
        assert found is not None
        session.expunge(found)
        return found
