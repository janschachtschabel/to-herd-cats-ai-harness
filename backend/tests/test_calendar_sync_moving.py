"""A Google account's access (plan M10 decisions 13 and 18, task 13c): it waits for the
person's consent, the end of the OAuth flow resumes it, and a calendar app's new
endpoints drop the access (`connectors/moving.py`: the secret goes only where it was
given for) while the account, its links and its mirrored calendars stay: the person
connects again."""

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import secrets
from app.modules.calendars.sync import providers
from app.modules.calendars.sync.models import AccountState, CalendarAccount
from app.modules.connectors.models import Connector
from app.modules.connectors.purposes import Purpose
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.oauth.clients import ClientService
from app.modules.oauth.schemas import ClientUpdate
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_oauth import callback_for, query_of
from tests.factories_purposes import calendar_client, sync_on
from tests.support.fake_calendar_provider import FakeCalendarProvider
from tests.support.oauth_stub import OAuthStub

ACCOUNTS = "/api/calendar/accounts"


async def _account(session: AsyncSession, account_id: str) -> CalendarAccount:
    found = await session.scalar(
        select(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(account_id))
        .execution_options(populate_existing=True)
    )
    assert found is not None
    return found


async def test_consent_resumes_a_waiting_google_account(
    people: People,
    oauth_egress: OAuthStub,
    public_url: str,
    secret_key: None,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(providers.PROVIDERS, "caldav", FakeCalendarProvider())  # no server
    await sync_on(people.admin)
    google = await calendar_client(session, people.users["admin"], oauth_egress)
    made = await people.alice.post(
        ACCOUNTS, json={"provider": "google", "oauth_client_id": str(google.id)}
    )
    assert made.status_code == 201, made.text
    assert (made.json()["state"], made.json()["origins"]) == (
        "needs_reconnect",
        ["https://www.googleapis.com"],
    )
    started = await people.alice.post(f"{ACCOUNTS}/{made.json()['id']}/authorize")
    assert started.status_code == 200, started.text
    url = started.json()["authorization_url"]
    r = await people.alice.get(callback_for(url), params=oauth_egress.state.authorize(url))
    assert r.status_code == 303
    assert query_of(r.headers["location"])["status"] == "connected"
    account = await _account(session, made.json()["id"])
    assert (account.state, account.last_code, account.version) == (AccountState.ACTIVE, None, 2)
    caldav = await people.alice.post(
        ACCOUNTS,
        json={
            "provider": "caldav",
            "origins": ["https://dav.example.com"],
            "username": "a",
            "password": "b",
        },
    )
    refused = await people.alice.post(f"{ACCOUNTS}/{caldav.json()['id']}/authorize")
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "connector.not_oauth")


async def test_a_new_origin_disconnects_the_account(
    people: People, oauth_egress: OAuthStub, secret_key: None, session: AsyncSession
) -> None:
    await sync_on(people.admin)
    google = await calendar_client(session, people.users["admin"], oauth_egress)
    made = await people.alice.post(
        ACCOUNTS, json={"provider": "google", "oauth_client_id": str(google.id)}
    )
    account = await _account(session, made.json()["id"])
    connector = await session.get(Connector, account.connector_id)
    assert connector is not None
    connector.secret_ref = secrets.encrypt("access-token")
    account.state = AccountState.ACTIVE
    await session.flush()
    version = account.version

    admin = await actor_of(session, people.users["admin"])
    change = ClientUpdate(token_endpoint=f"{oauth_egress.url}/token2", version=google.version)
    await ClientService(session, Purpose.CALENDAR).update(admin, google.id, change)

    kept = await session.get(Connector, account.connector_id, populate_existing=True)
    assert kept is not None and (kept.secret_ref, kept.refresh_token_ref) == (None, None)
    account = await _account(session, made.json()["id"])
    assert (account.state, account.last_code, account.version) == (
        AccountState.NEEDS_RECONNECT,
        "calendar_sync.origin_moved",
        version + 1,
    )
    told = await session.scalar(
        select(Notification).where(
            Notification.user_id == people.users["alice"].id,
            Notification.reason == NotificationReason.CALENDAR_SYNC,
        )
    )
    assert told is not None and told.calendar_account_id == account.id
