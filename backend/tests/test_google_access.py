"""The Google access (plan M10 task 14): the token renewed once when Google refuses it,
also under two workers; a revoked grant; waiting when Google asks; every request
through the egress guard to a confirmed origin; the token in no log or error; the
template of the app asking for offline access and the two scopes."""

import asyncio
import logging
from urllib.parse import parse_qsl, urlsplit

import pytest
from httpx import AsyncClient

from app.core import egress
from app.core.egress import Network
from app.core.pagination import PageParams
from app.modules.calendars.sync.engine import sync_account
from app.modules.calendars.sync.google import client as google_client
from app.modules.calendars.sync.google.preset import SCOPES
from app.modules.calendars.sync.links import LinkService
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.models import AccountState
from app.modules.calendars.sync.provider import (
    Access,
    NotAuthorized,
    OutItem,
    Throttled,
    Unavailable,
)
from tests.factories_calendar_accounts import ACCOUNTS, Syncing, syncing
from tests.factories_calendar_sync import account_of, clock
from tests.factories_google import (
    CAL,
    REFRESH,
    TOKEN,
    _google_stub,
    _oauth_stub,
    access_for,
    google_egress,
    google_linked,
    google_stub,
    oauth_stub,
    provider_for,
    real_units,
    state_of,
)
from tests.factories_oauth import callback_for, public_url
from tests.real_db import RealDb
from tests.support.clock import SettableClock
from tests.support.google_calendar_stub import GoogleStub
from tests.support.oauth_stub import OAuthStub
from tests.test_google_provider_writes import single

__all__ = [
    "_google_stub",
    "_oauth_stub",
    "clock",
    "google_egress",
    "google_stub",
    "oauth_stub",
    "public_url",
    "syncing",
]

OLD = "ya29.expired-token-0"


async def test_the_token_is_renewed_once_under_two_workers(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_units(real_db, monkeypatch)
    at = await google_linked(real_db, google_egress, oauth_stub, clock, token=OLD)
    google_egress.state.refused = {OLD}
    oauth_stub.state.delay = 0.3  # both refused before the first renewal ends
    provider = provider_for(google_egress)
    results = await asyncio.gather(
        sync_account(real_db.database, at.account_id, provider, clock),
        sync_account(real_db.database, at.account_id, provider, clock),
    )
    assert [r.outcome for r in results] == ["synced", "synced"]
    assert len(oauth_stub.state.token_requests("refresh_token")) == 1
    (fresh,) = oauth_stub.state.issued
    sent = [r.headers["authorization"] for r in google_egress.state.log]
    assert sent.count(f"Bearer {OLD}") == 2  # each worker's first request, refused
    assert set(sent) == {f"Bearer {OLD}", f"Bearer {fresh}"}


async def test_a_revoked_grant_sets_needs_reconnect(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_units(real_db, monkeypatch)
    at = await google_linked(real_db, google_egress, oauth_stub, clock, token=OLD)
    google_egress.state.refused = {OLD}
    oauth_stub.state.refresh.pop(REFRESH)  # she revoked the grant at Google
    result = await sync_account(real_db.database, at.account_id, provider_for(google_egress), clock)
    assert result.outcome == "needs_reconnect"
    account = await account_of(real_db, at.account_id)
    assert (account.state, account.last_code) == (
        AccountState.NEEDS_RECONNECT,
        NotAuthorized.code,
    )


async def test_listing_her_calendars_renews_a_refused_token_as_a_round_does(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Review R14-15: the list and the round judge and renew an access one way."""
    real_units(real_db, monkeypatch)
    at = await google_linked(real_db, google_egress, oauth_stub, clock, token=OLD)
    google_egress.state.refused = {OLD}
    providers = {"google": provider_for(google_egress)}
    async with real_db.database.session_factory() as session:
        actor = await person(session, at.user_id)
        service = LinkService(session, between=session.commit, providers=providers)
        page = await service.remote_calendars(actor, at.account_id, PageParams())
        await session.commit()
    assert [c.calendar.remote_id for c in page.items] == [CAL]
    assert len(oauth_stub.state.token_requests("refresh_token")) == 1


async def test_google_asking_to_wait_is_throttled(google_egress: GoogleStub) -> None:
    google_egress.state.calendar(CAL)
    provider, access = provider_for(google_egress), access_for(google_egress)
    google_egress.state.fail(429, "rateLimitExceeded", retry_after="7")
    with pytest.raises(Throttled) as waited:
        await provider.calendars(access)
    assert waited.value.retry_after.total_seconds() == 7
    google_egress.state.fail(403, "userRateLimitExceeded")
    with pytest.raises(Throttled) as waited:
        await provider.changes(access, state_of(), None)
    assert waited.value.retry_after.total_seconds() == 60
    google_egress.state.fail(403, "quotaExceeded")
    with pytest.raises(Throttled) as waited:
        await provider.changes(access, state_of(), None)
    assert waited.value.retry_after.total_seconds() == 3600
    google_egress.state.fail(403, "insufficientPermissions")
    with pytest.raises(NotAuthorized):
        await provider.calendars(access)
    google_egress.state.fail(503)
    with pytest.raises(Unavailable) as failed:
        await provider.calendars(access)
    assert failed.value.code == "calendar_sync.http_503"


async def test_every_request_goes_through_the_egress_guard(
    google_egress: GoogleStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    google_egress.state.calendar(CAL)
    guarded: list[egress.EgressRules] = []
    real = egress.client

    def counted(rules: egress.EgressRules, **kwargs: object) -> object:
        guarded.append(rules)
        return real(rules, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(google_client.egress, "client", counted)
    provider, access = provider_for(google_egress), access_for(google_egress)
    await provider.calendars(access)
    await provider.identity(access)
    stored = await provider.put(access, state_of(), OutItem("abcde12345", single()), etag=None)
    await provider.changes(access, state_of(), None)
    await provider.delete(access, state_of(), "abcde12345", etag=stored.etag)
    assert len(guarded) == 5
    assert all(not r.allow_private and not r.allow_http for r in guarded)
    agents = {r.headers["user-agent"] for r in google_egress.state.log}
    assert len(agents) == 1 and agents.pop().startswith("to-herd-cats-ai/")

    # The loopback address is private: without the test's allowance the guard refuses.
    monkeypatch.setattr(egress, "_network", Network(resolver=egress._network.resolver))
    with pytest.raises(Unavailable) as refused:
        await provider.calendars(access)
    assert refused.value.code == "calendar_sync.blocked"
    # An origin she did not confirm is never asked.
    before = len(google_egress.state.log)
    with pytest.raises(Unavailable) as elsewhere:
        await provider.calendars(Access(access.headers, ("https://www.googleapis.com",)))
    assert elsewhere.value.code == "calendar_sync.origin_refused"
    assert len(google_egress.state.log) == before


async def test_the_access_token_never_reaches_logs_or_errors(
    real_db: RealDb,
    google_egress: GoogleStub,
    oauth_stub: OAuthStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    real_units(real_db, monkeypatch)
    google_egress.state.calendar(CAL)
    provider, access = provider_for(google_egress), access_for(google_egress)
    failures: list[Exception] = []
    for status in (401, 500, 404):
        google_egress.state.fail(status, "authError")
        try:
            await provider.calendars(access)
        except Exception as exc:  # noqa: BLE001 (each failure is looked at)
            failures.append(exc)
    at = await google_linked(real_db, google_egress, oauth_stub, clock, token=OLD)
    google_egress.state.refused = {OLD}
    oauth_stub.state.refresh.pop(REFRESH)
    await sync_account(real_db.database, at.account_id, provider, clock)
    assert len(failures) == 3
    texts = [repr(access), caplog.text, *(f"{e!s} {e!r} {e.args}" for e in failures)]
    for secret in (TOKEN, OLD, REFRESH):
        assert all(secret not in text for text in texts)


async def test_the_preset_asks_for_offline_access_and_the_two_scopes(
    syncing: Syncing, google_egress: GoogleStub, public_url: str
) -> None:
    body = {"name": "Google", "client_id": "123.apps.googleusercontent.com"}
    body["client_secret"] = {"value": "GOCSPX-secret"}  # type: ignore[assignment]
    made = await syncing.admin_client.post("/api/admin/calendar/oauth-clients/google", json=body)
    assert made.status_code == 201, made.text
    app = made.json()
    assert (app["authorization_endpoint"], app["token_endpoint"], app["issuer"]) == (
        "https://accounts.google.com/o/oauth2/v2/auth",
        "https://oauth2.googleapis.com/token",
        "https://accounts.google.com",
    )
    assert "client_secret" not in app and "GOCSPX" not in made.text
    url = await _consent_url(syncing.client, app["id"])
    parts = urlsplit(url)
    query = dict(parse_qsl(parts.query))
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == app["authorization_endpoint"]
    assert (query["access_type"], query["prompt"]) == ("offline", "consent")
    assert query["scope"].split() == list(SCOPES)
    assert query["code_challenge_method"] == "S256"


async def test_google_gives_a_refresh_token_only_for_offline_access(
    syncing: Syncing, google_egress: GoogleStub, oauth_stub: OAuthStub, public_url: str
) -> None:
    oauth_stub.state.offline_only = True
    body = {
        "name": "Stub-Google",
        "authorization_endpoint": f"{oauth_stub.url}/authorize",
        "token_endpoint": f"{oauth_stub.url}/token",
        "client_id": oauth_stub.state.client_id,
        "client_secret": {"value": oauth_stub.state.client_secret},
        "scopes": " ".join(SCOPES),
    }
    made = await syncing.admin_client.post("/api/admin/calendar/oauth-clients", json=body)
    assert made.status_code == 201, made.text
    url = await _consent_url(syncing.client, made.json()["id"])
    back = await syncing.client.get(callback_for(url), params=oauth_stub.state.authorize(url))
    assert back.status_code == 303
    assert oauth_stub.state.authorizations[-1]["access_type"] == "offline"
    (issued,) = oauth_stub.state.token_requests("authorization_code")
    assert issued is not None and len(oauth_stub.state.refresh) == 1


async def _consent_url(client: AsyncClient, app_id: str) -> str:
    account = await client.post(ACCOUNTS, json={"provider": "google", "oauth_client_id": app_id})
    assert account.status_code == 201, account.text
    started = await client.post(f"{ACCOUNTS}/{account.json()['id']}/authorize")
    assert started.status_code == 200, started.text
    url: str = started.json()["authorization_url"]
    return url
