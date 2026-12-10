"""Sending one mail through Gmail (plan M11 decision 15, I7, task 10): `messages.send`
with the mail as `raw` (base64url) and, for a reply, its `threadId`.

- Before anything is asked (`ValueError`): the checks every provider makes
  (`mail/outgoing.py`); the thread in Gmail's fixed id form; and, as Gmail sends to
  the addresses of the head and not to an envelope, the head says exactly that: its
  From the mailbox's address, no Bcc, and its To and Cc together exactly
  `recipients` (by casefold, each once). The whole head is read for it
  (`head_fields`, review R10-1/R10-4): every line before the blank one a field, From,
  To, Cc and Bcc each at most once, To and Cc whole (up to
  `headers.MAX_LIST_FIELD` characters). Gmail files the sent copy itself
  (`file_sent` is always True and asks nothing).
- The outcome by Gmail's status (decision 15): 2xx sent; 401 (after one renewal) and
  any other 4xx but 408 and 429 `SendRefused` (surely nothing went out: Google
  refused the request; 403 refusing the grant `mail.auth_failed`, a 403 asking to
  wait `mail.throttled`, any other `mail.send_refused`); 408, 429 and every
  5xx `SendUnknown` (it may have gone), and so is any other answer that is neither
  2xx nor 4xx (a 1xx or a 3xx, say from a proxy: `mail.protocol`, review R10-5, as
  R9c-2 for SMTP). A failure before the request could go out
  (blocked, TLS, a token that could not be had) is `SendRefused` with its code; a
  timeout, a broken connection or an answer that does not read after it may have
  gone out is `SendUnknown`. Nothing is sent again on its own.
"""

import base64
import json
import re
from collections.abc import Sequence

from app.core.google_api import json_of
from app.core.google_transport import QUOTA, REFUSED, THROTTLED, reason_of
from app.modules.mail import outgoing, provider, remote_ids
from app.modules.mail.gmail.asking import Asking
from app.modules.mail.mime.headers import MAX_LIST_FIELD, listed
from app.modules.mail.provider import Access, MailFailed, SendRefused, SendUnknown

SEND_ANSWER_BYTES = 64 * 1024
# The request may have gone out: the outcome is unknown.
MAY_HAVE_GONE = frozenset(
    {provider.TIMEOUT, provider.UNREACHABLE, provider.PROTOCOL, provider.TOO_LARGE}
)
UNKNOWN_STATUSES = frozenset({408, 429})
CHECKED = ("from", "to", "cc", "bcc")  # fields Gmail sends by: each at most once
MAX_HEAD_LINES = 10_000  # `writing.compose` writes a few hundred at most
_FIELD = re.compile(rb"([!-9;-~]+):")  # a field's name (as `mime/headers.py`)


def head_fields(message: bytes) -> dict[str, str]:
    """Each of `CHECKED` in `message`'s whole head (CRLF lines, 7-bit), unfolded and
    whole; `ValueError` for a line that is no field, a name given twice or a field
    beyond `MAX_LIST_FIELD` characters."""
    end = message.find(b"\r\n\r\n")
    head = message if end < 0 else message[: end + 2]
    lines = head.split(b"\r\n")
    if lines[-1] == b"":
        lines.pop()
    if len(lines) > MAX_HEAD_LINES:
        raise ValueError("the head of a mail to send is too long")
    found: dict[str, list[bytes]] = {}
    current: list[bytes] | None = None
    for number, line in enumerate(lines):
        if line[:1] in (b" ", b"\t"):
            if number == 0:
                raise ValueError("the head begins with a folded line")
            if current is not None:
                current.append(line)
            continue
        match = _FIELD.match(line)
        if match is None:
            raise ValueError("every line of the head is a field")
        name = match.group(1).decode("ascii").lower()
        current = None
        if name in CHECKED:
            if name in found:
                raise ValueError("From, To, Cc and Bcc are each given at most once")
            current = found[name] = [line[match.end() :]]
    fields = {name: b"".join(parts).decode("ascii") for name, parts in found.items()}
    if any(len(value) > MAX_LIST_FIELD for value in fields.values()):
        raise ValueError("To and Cc read as addresses")
    return fields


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
    fields = head_fields(message)
    if "bcc" in fields:
        raise ValueError("Gmail would send to a Bcc: none is written")
    senders = listed(fields.get("from")).addresses
    if [one.address.casefold() for one in senders] != [sender.casefold()]:
        raise ValueError("the mail's From is the mailbox's address")
    shown: list[str] = []
    for name in ("to", "cc"):
        found = listed(fields.get(name), limit=MAX_LIST_FIELD)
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
    if not 400 <= status < 500:  # no refusal: it may have gone (review R10-5)
        raise SendUnknown(provider.PROTOCOL)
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
