"""Drive connections through the API (plan M11 task 3): `drive_google` (the Drive and
OAuth stubs reachable, the identity asked at the Drive stub, a public address for the
callback), `drive_app` (the organisation's Drive app at the OAuth stub, made by the
admin) and helpers that start a connection and bring the consent back. Test modules
import the fixtures (`__all__`)."""

import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.connectors.models import Purpose
from app.modules.drive import identity, reaching
from app.modules.drive.models import DriveAccount
from app.modules.oauth.models import OAuthClient
from tests.factories_dms import People
from tests.factories_drive import _drive_stub, _oauth_stub, drive_egress, drive_stub, oauth_stub
from tests.factories_integrations import app_of
from tests.factories_oauth import callback_for, public_url, query_of
from tests.support.google_drive_stub import DriveStub
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "oauth_stub",
    "public_url",
]

ACCOUNTS = "/api/drive/accounts"
ADMIN = "/api/admin/drive-accounts"


def space_account(space_id: object) -> str:
    return f"/api/spaces/{space_id}/drive-account"


@pytest.fixture
def drive_google(
    drive_egress: DriveStub, public_url: str, monkeypatch: pytest.MonkeyPatch
) -> DriveStub:
    monkeypatch.setattr(identity, "BASE", drive_egress.base)
    monkeypatch.setattr(identity, "ORIGINS", (drive_egress.origin,))
    monkeypatch.setattr(reaching, "BASE", drive_egress.base)
    monkeypatch.setattr(reaching, "ORIGINS", (drive_egress.origin,))
    return drive_egress


@pytest.fixture
async def drive_app(
    drive_google: DriveStub, oauth_stub: OAuthStub, people: People, session: AsyncSession
) -> OAuthClient:
    return await app_of(session, people.users["admin"], oauth_stub, Purpose.DRIVE)


@dataclass(frozen=True)
class Connected:
    account: dict[str, Any]  # as the start answered it
    status: str  # the flow's end (`/drive/connected?status=…`)


async def start(
    client: AsyncClient,
    app: OAuthClient,
    *,
    space_id: object = None,
    label: str | None = None,
    expect: int = 201,
) -> dict[str, Any]:
    body: dict[str, Any] = {"oauth_client_id": str(app.id)}
    if label is not None:
        body["label"] = label
    r = await client.post(space_account(space_id) if space_id else ACCOUNTS, json=body)
    assert r.status_code == expect, r.text
    found: dict[str, Any] = r.json()
    return found


async def consent(client: AsyncClient, oauth: OAuthStub, url: str) -> str:
    """The browser back at the app's callback after approval; the flow's status."""
    r = await client.get(callback_for(url), params=oauth.state.authorize(url))
    assert r.status_code in (302, 303, 307), r.text
    return query_of(r.headers["location"])["status"]


async def connect(
    client: AsyncClient,
    oauth: OAuthStub,
    app: OAuthClient,
    *,
    space_id: object = None,
    label: str | None = None,
) -> Connected:
    started = await start(client, app, space_id=space_id, label=label)
    status = await consent(client, oauth, started["authorization_url"])
    return Connected(started["account"], status)


async def row(session: AsyncSession, account_id: object) -> DriveAccount | None:
    return await session.scalar(
        select(DriveAccount)
        .where(DriveAccount.id == uuid.UUID(str(account_id)))
        .execution_options(populate_existing=True)
    )


async def audits(session: AsyncSession, action: str) -> list[AuditLog]:
    found = await session.scalars(
        select(AuditLog).where(AuditLog.action == action).order_by(AuditLog.created_at)
    )
    return list(found)
