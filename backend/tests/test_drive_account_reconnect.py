"""Connecting a Drive connection again and letting it go (plan M11 decision 3, task
3): "Neu verbinden" keeps the row and refuses another Google account; disconnecting
revokes the tokens at Google and deletes the row and its connector (links, task 4,
keep their titles by their foreign key's `SET NULL`, proved there); a stale version
answers 409."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.connectors.models import Connector
from app.modules.oauth.models import OAuthClient
from tests.factories_dms import People
from tests.factories_drive_accounts import (
    ACCOUNTS,
    _drive_stub,
    _oauth_stub,
    audits,
    connect,
    consent,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
    row,
)
from tests.factories_integrations import switch_on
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

REFUSED = "google.not_authorized"


async def _state(client: object, account_id: str) -> dict[str, object]:
    items = (await client.get(ACCOUNTS)).json()["items"]  # type: ignore[attr-defined]
    found: dict[str, object] = next(a for a in items if a["id"] == account_id)
    return found


async def test_reconnecting_keeps_the_row_and_its_links_and_refuses_another_google_account(
    people: People,
    drive_app: OAuthClient,
    oauth_stub: OAuthStub,
    drive_google: DriveStub,
    session: AsyncSession,
) -> None:
    await switch_on(people.admin, mail=False)
    hers = await connect(people.alice, oauth_stub, drive_app)
    stored = await row(session, hers.account["id"])
    assert stored is not None
    kept = (stored.google_sub_hash, stored.connector_id)
    connector = await session.get(Connector, stored.connector_id)
    assert connector is not None
    secret = connector.secret_ref
    url = f"{ACCOUNTS}/{hers.account['id']}/reconnect"
    r = await people.alice.post(url, json={"version": stored.version})
    assert r.status_code == 200, r.text
    drive_google.state.subject = "permission-2"  # she chooses another Google account
    assert await consent(people.alice, oauth_stub, r.json()["authorization_url"]) == (
        "other_account"
    )
    stored = await row(session, hers.account["id"])
    assert stored is not None and (stored.google_sub_hash, stored.connector_id) == kept
    assert stored.shown_state == "active"  # nothing changed
    connector = await session.get(Connector, stored.connector_id, populate_existing=True)
    assert connector is not None and connector.secret_ref == secret
    # The new token is forgotten, never revoked: at Google a revocation takes the whole
    # grant of the account and app (review M11 R3-2; it asserted the opposite before).
    assert oauth_stub.state.revoked == []
    drive_google.state.subject = "permission-1"
    r = await people.alice.post(url, json={"version": stored.version})
    assert await consent(people.alice, oauth_stub, r.json()["authorization_url"]) == "connected"
    stored = await row(session, hers.account["id"])
    assert stored is not None and stored.shown_state == "active"  # the same row
    assert (await audits(session, "drive.connected"))[-1].details == {
        "ownership": "person",
        "first": False,
    }


async def test_disconnecting_revokes_and_keeps_links_as_titles(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub, session: AsyncSession
) -> None:
    await switch_on(people.admin, mail=False)
    hers = await connect(people.alice, oauth_stub, drive_app)
    token = oauth_stub.state.issued[-1]
    await switch_on(people.admin, drive=False, mail=None)  # disconnecting needs no switch
    shown = await _state(people.alice, hers.account["id"])
    url = f"{ACCOUNTS}/{hers.account['id']}"
    r = await people.alice.delete(url, params={"version": shown["version"]})
    assert r.status_code == 204, r.text
    assert oauth_stub.state.revoked == [f"rt-{token[3:]}", token]
    assert await row(session, hers.account["id"]) is None
    assert await session.scalar(select(func.count()).select_from(Connector)) == 0
    assert (await audits(session, "drive.disconnected"))[-1].details == {
        "reason": "disconnected",
        "ownership": "person",
    }
    assert (await people.alice.get(ACCOUNTS)).json()["items"] == []


async def test_disconnect_with_a_stale_version_answers_409(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub, session: AsyncSession
) -> None:
    await switch_on(people.admin, mail=False)
    hers = await connect(people.alice, oauth_stub, drive_app)
    url = f"{ACCOUNTS}/{hers.account['id']}"
    shown = await _state(people.alice, hers.account["id"])
    r = await people.alice.patch(url, json={"label": "Neu", "version": shown["version"]})
    assert r.status_code == 200 and r.json()["version"] == shown["version"] + 1
    for r in (
        await people.alice.delete(url, params={"version": shown["version"]}),
        await people.alice.patch(url, json={"label": "Alt", "version": shown["version"]}),
    ):
        assert (r.status_code, r.json()["error"]["code"]) == (
            409,
            "drive.account_version_conflict",
        )
        assert r.json()["error"]["details"] == {"current_version": shown["version"] + 1}
    assert await row(session, hers.account["id"]) is not None
    assert oauth_stub.state.revoked == []


async def test_relearning_the_account_under_an_unknown_key_is_audited(
    people: People,
    drive_app: OAuthClient,
    oauth_stub: OAuthStub,
    drive_google: DriveStub,
    session: AsyncSession,
) -> None:
    """Review M11 R3-6: a hash kept under a key neither current nor previous cannot be
    judged; "Neu verbinden" learns the account anew and says so in the audit (ids only),
    as the calendar does (`calendar.account_identity_relearned`)."""
    await switch_on(people.admin, mail=False)
    hers = await connect(people.alice, oauth_stub, drive_app)
    stored = await row(session, hers.account["id"])
    assert stored is not None
    stored.google_sub_hash = "ab" * 8 + "." + "0" * 64  # made under a key that is gone
    await session.flush()
    assert await audits(session, "drive.account_identity_relearned") == []
    r = await people.alice.post(
        f"{ACCOUNTS}/{hers.account['id']}/reconnect", json={"version": stored.version}
    )
    drive_google.state.subject = "permission-2"  # any account is taken now
    assert await consent(people.alice, oauth_stub, r.json()["authorization_url"]) == "connected"
    relearned = await audits(session, "drive.account_identity_relearned")
    assert [(a.target_type, a.target_id, a.details) for a in relearned] == [
        ("drive_account", stored.id, {"ownership": "person"})
    ]
    stored = await row(session, hers.account["id"])
    assert stored is not None and stored.google_sub_hash is not None
    assert not stored.google_sub_hash.startswith("ab" * 8)
