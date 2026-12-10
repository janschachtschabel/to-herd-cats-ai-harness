"""A Gmail mailbox's inbox through the same routes (plan M11 tasks 10 and 12): listed,
searched and read at the Gmail stub, its ids in Gmail's form, an IMAP id refused before
anything is asked."""

from app.modules.oauth.models import OAuthClient
from tests.factories_dms import People
from tests.factories_inbox import message, messages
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


async def test_a_gmail_inbox_is_listed_searched_and_read(
    oauth_units: None,
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailStub,
) -> None:
    box = (await connect_gmail(people.alice, oauth_stub, mail_app)).mailbox
    first = gmail_mailing.state.put(mail(1, subject="Rechnung"), arrived=START)
    gmail_mailing.state.put(mail(2, subject="Angebot"), arrived=START)
    r = await people.alice.get(messages(box["id"]), params={"limit": 1})
    assert r.status_code == 200, r.text
    page = r.json()
    assert [m["subject"] for m in page["items"]] == ["Angebot"]
    r = await people.alice.get(messages(box["id"]), params={"cursor": page["next_cursor"]})
    assert [m["remote_id"] for m in r.json()["items"]] == [first]
    r = await people.alice.get(f"{messages(box['id'])}/search", params={"q": "Rechnung"})
    assert [m["subject"] for m in r.json()["items"]] == ["Rechnung"]
    r = await people.alice.get(message(box["id"], first))
    assert r.status_code == 200, r.text
    assert (r.json()["subject"], r.json()["text"]) == ("Rechnung", "Body 1")
    asked = len(gmail_mailing.state.log)
    r = await people.alice.get(message(box["id"], "7-1"))
    assert (r.status_code, r.json()["error"]["code"]) == (404, "mail.not_found")
    assert len(gmail_mailing.state.log) == asked
