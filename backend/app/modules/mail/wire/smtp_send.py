"""Sending one mail over SMTP (plan M11 decision 15, I7), to everyone shown or to nobody.

- `envelope` (on the event loop, before anything is dialled): the sender is the
  mailbox's own address, the recipients 1 to `MAX_RECIPIENTS` plain addresses
  (`_ADDRESS`: ASCII, no blank, bracket or line break, at most one `@`, never `=?`),
  none twice; the mail 7-bit text of at most `MAX_SEND_BYTES` (what `writing.compose`
  writes). Anything else is a `ValueError`: no server is asked.
- `transmit` (in the pool's thread, on a signed-in client): `MAIL FROM:<sender>`,
  `RCPT TO:<…>` for each recipient, then `DATA`, step by step, never `sendmail` (which
  sends to whoever the server took). One recipient refused: `RSET`, nobody gets the
  mail, `mail.recipient_refused`; a refusal is noted in `Progress`, never raised, so
  the client says goodbye (`QUIT`) as after a send. The text is sent with its lines
  ended by CRLF and a leading dot doubled (RFC 5321 4.5.2), then `.`.
- `Progress` notes how far it came, and `outcome` (on the event loop, after the call
  ended or was cut) says what that means: the server took the mail (`accepted`: done,
  whatever the goodbye did); it refused (`refused`, a reply to MAIL, RCPT, DATA, or a
  4xx/5xx to the end of the text): `SendRefused`; any other answer to the text (no
  reply, 1xx, 3xx, 6xx) leaves both, `SendUnknown(mail.protocol)` (review R9c-2); the
  call broke off after the text began to go out (`text`): `SendUnknown`, the mail may have gone; before that: `SendRefused`, nothing
  went out (the text is the only thing a server could deliver). A call cut by its
  deadline is judged so too: its sockets are cut before `outcome` reads the progress,
  so nothing goes out afterwards.

The server's words are never read: only reply codes.
"""

import re
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass

from app.modules.mail.provider import (
    PROTOCOL,
    RECIPIENT_REFUSED,
    SEND_REFUSED,
    Access,
    MailFailed,
    SendRefused,
    SendUnknown,
)
from app.modules.mail.wire.imap_session import CHECK_BYTES
from app.modules.mail.wire.smtp_session import BoundedSMTP

MAX_RECIPIENTS = 50  # To and Cc together (decision 15)
MAX_SEND_BYTES = 4 * 1024 * 1024  # a draft's text of 100,000 characters, encoded
REPLY_BYTES = 512  # one reply to MAIL, RCPT or DATA, its continuation lines included
SEND_BYTES = CHECK_BYTES + (MAX_RECIPIENTS + 3) * REPLY_BYTES  # all a send reads
_ADDRESS = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]{1,64}@[A-Za-z0-9.-]{1,253}", re.ASCII)
_LINE_END = re.compile(rb"\r\n|\r|\n")
_DOT_START = re.compile(rb"^\.", re.MULTILINE)
_TAKEN = (250, 251)  # RCPT: will deliver, or will forward


@dataclass
class Progress:
    """How far one send came, noted by the thread, read by `outcome`."""

    text: bool = False  # the text began to go out
    accepted: bool = False  # the server confirmed the end of the text
    refused: str | None = None  # the server refused (a code of `SendRefused`)


def _address(value: object) -> str:
    if not isinstance(value, str) or _ADDRESS.fullmatch(value) is None or "=?" in value:
        raise ValueError("an envelope address is a plain ASCII address")
    return value


def envelope(access: Access, raw: bytes, recipients: Sequence[str]) -> tuple[str, list[str]]:
    """The sender and recipients, checked (`ValueError` before anything is dialled)."""
    if access.kind != "imap" or access.smtp is None:
        raise ValueError("sending over SMTP needs the SMTP endpoint")
    sender = _address(access.address)
    if isinstance(recipients, str) or not 0 < len(recipients) <= MAX_RECIPIENTS:
        raise ValueError("send to 1 to 50 recipients")
    checked = [_address(recipient) for recipient in recipients]
    if len({address.casefold() for address in checked}) != len(checked):
        raise ValueError("a recipient is named twice")
    checked_raw(raw)
    return sender, checked


def checked_raw(raw: bytes) -> bytes:
    """`raw` if it is a mail we send (or file as sent): 7-bit text of at most
    `MAX_SEND_BYTES`, no NUL; else `ValueError`."""
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_SEND_BYTES or not raw.isascii():
        raise ValueError("a mail to send is 7-bit text of at most 4 MiB")
    if b"\0" in raw:
        raise ValueError("a mail to send holds no NUL")
    return raw


def crlf(raw: bytes) -> bytes:
    """`raw` with every line ended by CRLF (RFC 5322 2.3), as SMTP and APPEND want."""
    return _LINE_END.sub(b"\r\n", raw)


def text_of(raw: bytes) -> bytes:
    """`raw` as DATA carries it: CRLF line ends, leading dots doubled, the end mark."""
    text = _DOT_START.sub(b"..", crlf(raw))
    if not text.endswith(b"\r\n"):
        text += b"\r\n"
    return text + b".\r\n"


def _refuse(client: BoundedSMTP, progress: Progress, code: str) -> None:
    """The transaction reset (no recipient keeps it); nothing goes out. The client
    stays signed in, so the goodbye follows as after a send."""
    progress.refused = code
    with suppress(Exception):  # the refusal stands, whatever the reset does
        client.docmd("RSET")


def transmit(
    client: BoundedSMTP, sender: str, recipients: list[str], text: bytes, progress: Progress
) -> None:
    """One transaction; a refusal is noted in `progress`, never raised."""
    code, _ = client.docmd("MAIL", f"FROM:<{sender}>")
    if code != 250:
        return _refuse(client, progress, SEND_REFUSED)
    for recipient in recipients:
        code, _ = client.docmd("RCPT", f"TO:<{recipient}>")
        if code not in _TAKEN:
            return _refuse(client, progress, RECIPIENT_REFUSED)
    code, _ = client.docmd("DATA")
    if code != 354:
        return _refuse(client, progress, SEND_REFUSED)
    progress.text = True
    client.send(text)
    code, _ = client.getreply()
    if 200 <= code < 300:
        progress.accepted = True
    elif 400 <= code < 600:
        progress.refused = SEND_REFUSED
    # anything else (no reply, 1xx, 3xx, 6xx) leaves both: the text was with the
    # server, what it did is unknown (review R9c-2)


def outcome(progress: Progress, failure: MailFailed | None) -> MailFailed | None:
    """What a call that ended (in `failure`, or None) means for the mail (None: it
    was sent)."""
    if progress.accepted:
        return None
    if progress.refused is not None:
        return SendRefused(progress.refused, part="smtp")
    if failure is None:  # the text went out and the answer was no reply (review R9c-2)
        return SendUnknown(PROTOCOL, part="smtp")
    if progress.text:
        return SendUnknown(failure.code, part="smtp")
    return SendRefused(failure.code, part="smtp")
