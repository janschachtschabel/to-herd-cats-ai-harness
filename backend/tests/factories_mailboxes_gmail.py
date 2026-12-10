"""Gmail mailboxes through the API (plan M11 task 11): `gmail_profile_stub` (the local
https stand-in for Gmail's `users.getProfile`, reset per test), `gmail_mailing` (it and
the OAuth stub reachable, the profile asked there, a secret key, a public address for
the callback, the mail switch on), `mail_app` (the organisation's mail app at the OAuth
stub) and helpers that start a Gmail mailbox and bring the consent back. Test modules
import the fixtures (`__all__`)."""

import ipaddress
import ssl
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import egress
from app.core.config import get_settings
from app.core.egress import Network
from app.modules.connectors.models import Purpose
from app.modules.mail import gmail_profile
from app.modules.oauth.models import OAuthClient
from tests.factories_dms import People
from tests.factories_integrations import app_of, switch_on
from tests.factories_mcp import resolve_test_names
from tests.factories_oauth import _oauth_stub, callback_for, oauth_stub, public_url, query_of
from tests.support.gmail_profile_stub import GmailProfileStub
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_gmail_profile_stub",
    "_oauth_stub",
    "gmail_mailing",
    "gmail_profile_stub",
    "mail_app",
    "oauth_stub",
    "public_url",
]

MAILBOXES = "/api/mailboxes"


@pytest.fixture(scope="session")
def _gmail_profile_stub() -> Iterator[GmailProfileStub]:
    stub = GmailProfileStub().start()
    yield stub
    stub.stop()


@pytest.fixture
def gmail_profile_stub(_gmail_profile_stub: GmailProfileStub) -> Iterator[GmailProfileStub]:
    _gmail_profile_stub.state.reset()
    yield _gmail_profile_stub
    _gmail_profile_stub.state.reset()


@pytest.fixture
async def gmail_mailing(
    gmail_profile_stub: GmailProfileStub,
    oauth_stub: OAuthStub,
    public_url: str,
    people: People,
    monkeypatch: pytest.MonkeyPatch,
) -> GmailProfileStub:
    context = ssl.create_default_context(cafile=str(gmail_profile_stub.cert_path))
    context.load_verify_locations(cafile=str(oauth_stub.cert_path))
    network = Network(
        resolver=resolve_test_names,
        ssl_context=context,
        extra_allowed=(ipaddress.ip_network("127.0.0.1/32"),),
    )
    monkeypatch.setattr(egress, "_network", network)
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("m" * 48))
    monkeypatch.setattr(get_settings(), "secret_key_previous", None)
    monkeypatch.setattr(gmail_profile, "BASE", gmail_profile_stub.base)
    monkeypatch.setattr(gmail_profile, "ORIGINS", (gmail_profile_stub.origin,))
    await switch_on(people.admin, drive=False, mail=True)
    return gmail_profile_stub


@pytest.fixture
async def mail_app(
    gmail_mailing: GmailProfileStub, oauth_stub: OAuthStub, people: People, session: AsyncSession
) -> OAuthClient:
    return await app_of(session, people.users["admin"], oauth_stub, Purpose.MAIL)


@dataclass(frozen=True)
class Connected:
    mailbox: dict[str, Any]  # as the start answered it
    status: str  # the flow's end (`/mail/connected?status=…`)


async def start(
    client: AsyncClient, app: OAuthClient, *, space_id: object = None, expect: int = 201
) -> dict[str, Any]:
    url = f"/api/spaces/{space_id}/mailboxes" if space_id is not None else MAILBOXES
    r = await client.post(url, json={"kind": "gmail", "oauth_client_id": str(app.id)})
    assert r.status_code == expect, r.text
    found: dict[str, Any] = r.json()
    return found


async def consent(client: AsyncClient, oauth: OAuthStub, url: str) -> str:
    """The browser back at the app's callback after approval; the flow's status."""
    r = await client.get(callback_for(url), params=oauth.state.authorize(url))
    assert r.status_code in (302, 303, 307), r.text
    return query_of(r.headers["location"])["status"]


async def connect_gmail(
    client: AsyncClient, oauth: OAuthStub, app: OAuthClient, *, space_id: object = None
) -> Connected:
    started = await start(client, app, space_id=space_id)
    status = await consent(client, oauth, started["authorization_url"])
    return Connected(started["mailbox"], status)
