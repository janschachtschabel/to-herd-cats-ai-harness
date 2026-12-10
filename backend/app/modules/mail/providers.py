"""The mail providers this process serves, by a mailbox's `kind` (plan M11 decision 11):
`imap` (`wire/imap_provider.ImapProvider`) and `gmail` (`gmail/provider.GmailProvider`,
Task 10). A kind without one answers 409 `mailbox.provider_unavailable` (nothing
asked). Tests replace an entry."""

from app.core.errors import Conflict
from app.modules.mail.gmail.provider import GmailProvider
from app.modules.mail.provider import MailProvider
from app.modules.mail.wire.imap_provider import ImapProvider

PROVIDERS: dict[str, MailProvider] = {"imap": ImapProvider(), "gmail": GmailProvider()}


def provider_for(kind: str) -> MailProvider:
    found = PROVIDERS.get(kind)
    if found is None:
        raise Conflict(code="mailbox.provider_unavailable")
    return found
