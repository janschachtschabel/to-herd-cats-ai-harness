"""Sending through the Gmail provider (plan M11 task 10, decision 15, I7) against the
Gmail stub: a reply into its thread, the checks before Gmail is asked, and what each
answer means (sent, `SendUnknown`: it may have gone, `SendRefused`: surely not)."""

from datetime import timedelta

import pytest

from app.modules.mail import outgoing
from app.modules.mail.gmail.provider import GmailProvider
from app.modules.mail.provider import Access, MailFailed, SendRefused, SendUnknown
from tests.factories_gmail import (
    TOKEN,
    _gmail_stub,
    gmail_access,
    gmail_egress,
    gmail_stub,
    reply,
)
from tests.mail_provider_contract import START
from tests.support.clock import SettableClock
from tests.support.gmail_stub import GmailStub

__all__ = ["_gmail_stub", "gmail_access", "gmail_egress", "gmail_stub"]


def provider(**values: object) -> GmailProvider:
    return GmailProvider(clock=SettableClock(START + timedelta(days=30)), **values)  # type: ignore[arg-type]


async def test_a_reply_is_sent_into_its_thread(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    thread = "18c00000000000aa"
    recipients = ["bob@example.com", "anna@example.com"]
    await provider().send(gmail_access, reply(), recipients, thread=thread)
    assert gmail_egress.state.sent == [{"raw": outgoing.crlf(reply()), "threadId": thread}]
    sent_requests = gmail_egress.state.requests("POST", "/messages/send")
    assert len(sent_requests) == 1 and sent_requests[0].token == TOKEN
    asked = len(gmail_egress.state.log)
    assert await provider().file_sent(gmail_access, reply()) is True
    for raw, rcpts, thread_id in (
        (reply(Bcc="carl@example.com"), recipients, None),  # Gmail would send to it
        (reply(), ["anna@example.com"], None),  # Bob is in the head
        (reply(), [*recipients, "carl@example.com"], None),
        (reply(From="other@example.com"), recipients, None),
        (reply(), recipients, "1-2\r\nX"),
    ):
        with pytest.raises(ValueError):
            await provider().send(gmail_access, raw, rcpts, thread=thread_id)
    assert len(gmail_egress.state.log) == asked  # nothing asked for any of them


@pytest.mark.parametrize(
    ("status", "reason", "kind", "code"),
    [
        (500, None, SendUnknown, "mail.unreachable"),
        (503, None, SendUnknown, "mail.unreachable"),
        (408, None, SendUnknown, "mail.timeout"),
        (429, None, SendUnknown, "mail.throttled"),
        (400, "invalidArgument", SendRefused, "mail.send_refused"),
        (403, "insufficientPermissions", SendRefused, "mail.auth_failed"),
        (403, "rateLimitExceeded", SendRefused, "mail.throttled"),
        (401, None, SendRefused, "mail.auth_failed"),
    ],
)
async def test_a_5xx_on_send_is_unknown_and_a_400_is_refused(
    gmail_access: Access,
    gmail_egress: GmailStub,
    status: int,
    reason: str | None,
    kind: type[MailFailed],
    code: str,
) -> None:
    gmail_egress.state.script("/messages/send", status, reason=reason, times=2)
    with pytest.raises(kind) as caught:
        await provider().send(
            gmail_access, reply(), ["anna@example.com", "bob@example.com"], thread=None
        )
    assert caught.value.code == code and gmail_egress.state.sent == []
    assert caught.value.__cause__ is None and caught.value.__context__ is None


async def test_a_send_cut_by_its_deadline_is_unknown(
    gmail_access: Access, gmail_egress: GmailStub
) -> None:
    gmail_egress.state.head_delay = 0.0
    with pytest.raises(SendUnknown) as caught:
        await provider(call_seconds=0.0001).send(
            gmail_access, reply(), ["anna@example.com", "bob@example.com"], thread=None
        )
    assert caught.value.code == "mail.timeout"
