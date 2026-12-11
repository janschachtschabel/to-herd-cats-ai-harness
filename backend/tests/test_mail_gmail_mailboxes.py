"""Gmail mailboxes reach Gmail (plan M11 task 10): `access.for_use` hands out the
mailbox's Google access (its OAuth connector, to Gmail's origin only, never in a repr),
the provider reads with it, "Prüfen" asks the inbox's label and a refused grant leaves
the mailbox to be connected again; a token the key cannot read gives no access."""

import uuid

import pytest
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action
from app.core.config import get_settings
from app.core.errors import Conflict
from app.modules.mail import access
from app.modules.mail.providers import provider_for
from app.modules.oauth.models import OAuthClient
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_mailboxes import of, row
from tests.factories_mailboxes_gmail import (
    _gmail_stub,
    _oauth_stub,
    connect_gmail,
    gmail_mailing,
    gmail_stub,
    mail_app,
    oauth_stub,
    public_url,
)
from tests.factories_oauth import oauth_units
from tests.mail_provider_contract import START, mail
from tests.support.gmail_stub import ADDRESS, GmailStub
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_gmail_stub",
    "_oauth_stub",
    "gmail_mailing",
    "gmail_stub",
    "mail_app",
    "oauth_stub",
    "oauth_units",
    "public_url",
]


async def test_a_gmail_mailbox_hands_out_its_google_access(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailStub,
    session: AsyncSession,
) -> None:
    box = (await connect_gmail(people.alice, oauth_stub, mail_app)).mailbox
    actor = await actor_of(session, people.users["alice"])
    ref, given = await access.for_use(session, actor, uuid.UUID(box["id"]), Action.MAIL_READ)
    assert (ref.kind, ref.address, given.kind, given.address) == (
        "gmail",
        ADDRESS,
        "gmail",
        ADDRESS,
    )
    assert given.google is not None and given.google.origins == (gmail_mailing.origin,)
    token = oauth_stub.state.issued[0]
    assert token not in repr(given) and token not in repr(given.google)
    shown = gmail_mailing.state.put(mail(1), arrived=START)
    await session.commit()  # the provider is asked with no transaction open (I5)
    page = await provider_for("gmail").list_inbox(given, None, 5)
    assert [item.remote_id for item in page.items] == [shown]
    assert {r.token for r in gmail_mailing.state.log[1:]} == {token}


async def test_checking_a_gmail_mailbox_asks_its_inbox(
    oauth_units: None,
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailStub,
    session: AsyncSession,
) -> None:
    box = (await connect_gmail(people.alice, oauth_stub, mail_app)).mailbox
    r = await people.alice.post(f"{of(box['id'])}/check")
    assert r.status_code == 200, r.text
    assert (r.json()["state"], r.json()["last_code"]) == ("active", None)
    assert gmail_mailing.state.log[-1].path == "/gmail/v1/users/me/labels/INBOX"
    gmail_mailing.state.fail = 401  # the grant revoked at Google: renewed, still refused
    r = await people.alice.post(f"{of(box['id'])}/check")
    assert r.status_code == 200, r.text
    assert (r.json()["state"], r.json()["last_code"]) == ("needs_reconnect", "mail.auth_failed")
    stored = await row(session, box["id"])
    assert stored is not None and stored.state == "needs_reconnect"


async def test_a_token_the_key_cannot_read_gives_no_access(
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailStub,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    box = (await connect_gmail(people.alice, oauth_stub, mail_app)).mailbox
    monkeypatch.setattr(get_settings(), "secret_key", SecretStr("n" * 48))
    actor = await actor_of(session, people.users["alice"])
    with pytest.raises(Conflict) as caught:
        await access.for_use(session, actor, uuid.UUID(box["id"]), Action.MAIL_READ)
    assert caught.value.code == "mailbox.needs_reconnect"
    asked = len(gmail_mailing.state.log)
    r = await people.alice.post(f"{of(box['id'])}/check")
    assert (r.status_code, r.json()["error"]["code"]) == (409, "mailbox.needs_reconnect")
    assert len(gmail_mailing.state.log) == asked
