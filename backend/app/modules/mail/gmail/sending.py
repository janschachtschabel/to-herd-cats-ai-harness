"""Sending one mail through Gmail (plan M11 decision 15, I7, task 10): `messages.send`
with the mail as `raw` (base64url) and, for a reply, its `threadId`.

- Before anything is asked (`ValueError`): the checks every provider makes
  (`mail/outgoing.py`); the thread in Gmail's fixed id form; and, as Gmail sends to
  the addresses of the head and not to an envelope, the head says exactly that: its
  From the mailbox's address, no Bcc, and its To and Cc together exactly
  `recipients` (by casefold, each once). Gmail files the sent copy itself
  (`file_sent` is always True and asks nothing).
- The outcome by Gmail's status (decision 15): 2xx sent; 401 (after one renewal) and
  any other 4xx but 408 and 429 `SendRefused` (surely nothing went out: Google
  refused the request; 403 refusing the grant `mail.auth_failed`, a 403 asking to
  wait `mail.throttled`, any other `mail.send_refused`); 408, 429 and every
  5xx `SendUnknown` (it may have gone). A failure before the request could go out
  (blocked, TLS, a token that could not be had) is `SendRefused` with its code; a
  timeout, a broken connection or an answer that does not read after it may have
  gone out is `SendUnknown`. Nothing is sent again on its own.
"""

import base64
import json
from collections.abc import Sequence

from app.core.google_api import json_of
from app.core.google_transport import QUOTA, REFUSED, THROTTLED, reason_of
from app.modules.mail import outgoing, provider, remote_ids
from app.modules.mail.gmail.asking import Asking
from app.modules.mail.mime.headers import fields_of, listed
from app.modules.mail.provider import Access, MailFailed, SendRefused, SendUnknown

SEND_ANSWER_BYTES = 64 * 1024
# The request may have gone out: the outcome is unknown.
MAY_HAVE_GONE = frozenset(
    {provider.TIMEOUT, provider.UNREACHABLE, provider.PROTOCOL, provider.TOO_LARGE}
)
UNKNOWN_STATUSES = frozenset({408, 429})


def checked(
    access: Access, raw: bytes, recipients: Sequence[str], thread: str | None
) -> tuple[bytes, str | None]:
    """The body to send and its thread, or `ValueError`."""
    sender, checked_recipients = outgoing.recipients_of(access.address, recipients)
    message = outgoing.crlf(outgoing.checked_raw(raw))
    if thread is not None:
        try:
            thread = remote_ids.gmail(thread)
        except remote_ids.InvalidRemoteId:
            raise ValueError("a thread is a Gmail id") from None
    fields = fields_of(message, ("from", "to", "cc", "bcc"))
    if "bcc" in fields:
        raise ValueError("Gmail would send to a Bcc: none is written")
    senders = listed(fields.get("from")).addresses
    if [one.address.casefold() for one in senders] != [sender.casefold()]:
        raise ValueError("the mail's From is the mailbox's address")
    shown: list[str] = []
    for name in ("to", "cc"):
        found = listed(fields.get(name), limit=100_000)
        if not found.readable or found.limited:
            raise ValueError("To and Cc read as addresses")
        shown += [one.address.casefold() for one in found.addresses]
    if sorted(shown) != sorted(one.casefold() for one in checked_recipients):
        raise ValueError("To and Cc name exactly the recipients")
    return message, thread


async def send(asking: Asking, message: bytes, thread: str | None) -> None:
    body: dict[str, str] = {"raw": base64.urlsafe_b64encode(message).decode("ascii")}
    if thread is not None:
        body["threadId"] = thread
    try:
        answer = await asking.ask(
            "POST",
            "messages/send",
            None,
            SEND_ANSWER_BYTES,
            content=json.dumps(body).encode("ascii"),
            judge=False,
        )
    except MailFailed as failed:
        if failed.code in MAY_HAVE_GONE:
            raise SendUnknown(failed.code) from None
        raise SendRefused(failed.code) from None
    status = answer.status
    if 200 <= status < 300:
        return
    if status >= 500:
        raise SendUnknown(provider.UNREACHABLE)
    if status in UNKNOWN_STATUSES:
        raise SendUnknown(provider.TIMEOUT if status == 408 else provider.THROTTLED)
    reason = reason_of(json_of(answer.body)) if status == 403 else None
    if status == 401 or reason in REFUSED:
        raise SendRefused(provider.AUTH_FAILED)
    if reason in THROTTLED | QUOTA:
        raise SendRefused(provider.THROTTLED)
    raise SendRefused(provider.SEND_REFUSED)


def outcome(failed: MailFailed) -> MailFailed:
    """A failure of the call around a send (its deadline among them) as the send's."""
    if isinstance(failed, SendRefused | SendUnknown):
        return failed
    if failed.code in MAY_HAVE_GONE:
        return SendUnknown(failed.code)
    return SendRefused(failed.code)
