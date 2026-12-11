"""Sending through a Gmail mailbox (plan M11 decision 15, task 13): a reply keeps the
mail's Gmail thread, `messages.send` carries it, the head's From is the mailbox's address
and no copy is filed (Gmail files its own)."""

from email import message_from_bytes

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.oauth.models import OAuthClient
from tests.factories_dms import People
from tests.factories_drafts import draft_row, reply_url, send
from tests.factories_gmail import ADDRESS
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
from tests.support.gmail_stub import GmailStub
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

THREAD = "18c00000000000aa"


async def test_a_gmail_reply_keeps_its_thread_and_goes_from_the_mailbox(
    oauth_units: None,
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailStub,
    session: AsyncSession,
) -> None:
    box = (await connect_gmail(people.alice, oauth_stub, mail_app)).mailbox
    remote = gmail_mailing.state.put(mail(1, subject="Rechnung"), arrived=START, thread=THREAD)
    r = await people.alice.post(reply_url(box["id"], remote), json={})
    assert r.status_code == 201, r.text
    draft = r.json()
    assert draft["reply"] is True
    stored = await draft_row(session, draft["id"])
    assert stored is not None and stored.thread == THREAD
    sent = await send(people.alice, draft)
    assert sent["state"] == "sent" and sent["last_code"] is None
    [out] = gmail_mailing.state.sent
    assert out["threadId"] == THREAD
    head = message_from_bytes(out["raw"])
    assert head["From"] == ADDRESS
    assert head["Subject"] == "Re: Rechnung"
    assert stored.message_id in head["Message-ID"]
