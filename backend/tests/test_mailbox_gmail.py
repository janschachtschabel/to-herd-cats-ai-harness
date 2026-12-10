"""Gmail mailboxes (plan M11 decision 3, task 11): the row waits for the consent, the
consent tells its address (`users.getProfile`), "Neu verbinden" must reach the same
address, a failed answer stores nothing; a space's end revokes at Google first and a
moved mail app leaves its mailboxes waiting."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import run_after_commit
from app.modules.connectors.models import Connector, Purpose
from app.modules.mail import ending
from app.modules.mail.models import Mailbox
from app.modules.oauth.clients import ClientService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.schemas import ClientUpdate
from app.modules.spaces.models import Space, SpaceKind, SpaceRole
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_mailboxes import audits, of, row
from tests.factories_mailboxes_gmail import (
    _gmail_profile_stub,
    _oauth_stub,
    connect_gmail,
    consent,
    gmail_mailing,
    gmail_profile_stub,
    mail_app,
    oauth_stub,
    public_url,
    start,
)
from tests.factories_spaces import MakeSpace
from tests.support.gmail_profile_stub import ADDRESS, GmailProfileStub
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


async def test_a_gmail_mailbox_learns_its_address_at_the_consent(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailProfileStub,
    session: AsyncSession,
) -> None:
    started = await start(people.alice, mail_app)
    waiting = started["mailbox"]
    assert (waiting["state"], waiting["address"], waiting["kind"]) == (
        "needs_reconnect",
        None,
        "gmail",
    )
    assert started["authorization_url"].startswith(oauth_stub.url)
    status = await consent(people.alice, oauth_stub, started["authorization_url"])
    assert status == "connected"
    stored = await row(session, waiting["id"])
    assert stored is not None
    assert (stored.shown_state, stored.address, stored.last_code) == ("active", ADDRESS, None)
    assert stored.file_sent is False
    assert [path for path, _ in gmail_mailing.state.log] == ["/gmail/v1/users/me/profile"]
    assert gmail_mailing.state.log[0][1] == oauth_stub.state.issued[0]
    entry = (await audits(session, "mail.connected"))[-1]
    assert entry.details == {"kind": "gmail", "ownership": "person", "first": True}
    r = await people.alice.get("/api/mailboxes")
    assert [b["address"] for b in r.json()["items"]] == [ADDRESS]


async def test_reconnecting_gmail_must_reach_the_same_address(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailProfileStub,
    session: AsyncSession,
) -> None:
    box = (await connect_gmail(people.alice, oauth_stub, mail_app)).mailbox
    stored = await row(session, box["id"])
    assert stored is not None
    route_version = stored.route_version
    connector = await session.get(Connector, stored.connector_id)
    assert connector is not None
    secret = connector.secret_ref
    url = f"{of(box['id'])}/reconnect"
    r = await people.alice.post(url, json={"version": stored.version})
    assert r.status_code == 200, r.text
    again = r.json()
    assert again["mailbox"]["route_version"] == route_version + 1
    gmail_mailing.state.address = "someone.else@example.com"
    status = await consent(people.alice, oauth_stub, again["authorization_url"])
    assert status == "other_account"
    # The new tokens are forgotten, never revoked: at Google a revocation takes the
    # whole grant of account and app, the running access too (review M11 R3-2, R11-1).
    assert oauth_stub.state.revoked == []
    kept = await row(session, box["id"])
    assert kept is not None and kept.address == ADDRESS
    connector = await session.get(Connector, kept.connector_id, populate_existing=True)
    assert connector is not None and connector.secret_ref == secret  # the old tokens
    gmail_mailing.state.address = ADDRESS.upper()  # Google's spelling may differ
    r = await people.alice.post(url, json={"version": kept.version})
    assert r.status_code == 200, r.text
    status = await consent(people.alice, oauth_stub, r.json()["authorization_url"])
    assert status == "connected"
    kept = await row(session, box["id"])
    assert kept is not None and (kept.address, kept.shown_state) == (ADDRESS, "active")
    assert (await audits(session, "mail.connected"))[-1].details["first"] is False


async def test_a_failed_profile_answer_stores_nothing(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailProfileStub,
    session: AsyncSession,
) -> None:
    gmail_mailing.state.fail = 500
    connected = await connect_gmail(people.alice, oauth_stub, mail_app)
    assert connected.status == "failed"
    stored = await row(session, connected.mailbox["id"])
    assert stored is not None and stored.address is None
    assert stored.shown_state == "needs_reconnect"
    connector = await session.get(Connector, stored.connector_id, populate_existing=True)
    assert connector is not None and connector.secret_ref is None
    assert await audits(session, "mail.connected") == []


async def test_an_address_off_the_form_is_a_failure(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailProfileStub,
    session: AsyncSession,
) -> None:
    gmail_mailing.state.address = "no address\r\nBcc: x@example.com"
    connected = await connect_gmail(people.alice, oauth_stub, mail_app)
    assert connected.status == "failed"
    stored = await row(session, connected.mailbox["id"])
    assert stored is not None and stored.address is None


async def test_deleting_a_space_revokes_at_google_first(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    session: AsyncSession,
    make_space: MakeSpace,
) -> None:
    bob = people.users["bob"]
    team = await make_space(SpaceKind.TEAM, members=[(bob, SpaceRole.MODERATOR)])
    spaces = await connect_gmail(people.bob, oauth_stub, mail_app, space_id=team.id)
    assert spaces.status == "connected"
    await connect_gmail(people.bob, oauth_stub, mail_app)  # Bob's own stays
    issued = list(oauth_stub.state.issued)
    await ending.end_space(session, await actor_of(session, people.users["admin"]), team.id)
    await session.delete(await session.get(Space, team.id))
    await session.flush()
    await run_after_commit(session)
    assert issued[0] in oauth_stub.state.revoked  # the space's access token
    assert issued[1] not in oauth_stub.state.revoked  # Bob's own
    assert await row(session, spaces.mailbox["id"]) is None
    assert await session.scalar(select(func.count()).select_from(Mailbox)) == 1
    entry = (await audits(session, "mail.disconnected"))[-1]
    assert entry.details == {
        "reason": "space_deleted",
        "ownership": "space",
        "space_id": str(team.id),
    }


async def test_a_moved_mail_app_leaves_its_mailboxes_waiting(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    session: AsyncSession,
) -> None:
    box = (await connect_gmail(people.alice, oauth_stub, mail_app)).mailbox
    before = await row(session, box["id"])
    assert before is not None
    version = before.version
    admin = await actor_of(session, people.users["admin"])
    await ClientService(session, Purpose.MAIL).update(
        admin,
        mail_app.id,
        ClientUpdate(version=mail_app.version, token_endpoint=f"{oauth_stub.url}/token2"),
    )
    await session.flush()
    await run_after_commit(session)
    assert oauth_stub.state.issued[0] in oauth_stub.state.revoked
    after = await row(session, box["id"])
    assert after is not None and after.connector_id is None
    assert (after.shown_state, after.last_code) == ("needs_reconnect", "mail.access_lost")
    assert after.version > version
    assert after.address == ADDRESS  # the row stays; "Neu verbinden" needs the app
    r = await people.alice.post(f"{of(box['id'])}/reconnect", json={"version": after.version})
    assert (r.status_code, r.json()["error"]["code"]) == (422, "mailbox.app_required")
