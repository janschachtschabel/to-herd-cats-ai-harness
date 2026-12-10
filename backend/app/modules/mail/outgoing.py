"""What every provider checks of a mail to send before anything is asked (plan M11
decision 15, I7): SMTP (`wire/smtp_send.py`) and Gmail (`gmail/sending.py`).

- `recipients_of(sender, recipients)`: the sender is the mailbox's own address, the
  recipients 1 to `MAX_RECIPIENTS` plain addresses (`ADDRESS`: ASCII, no blank,
  bracket or line break, at most one `@`, never `=?`), none twice (by casefold).
- `checked_raw(raw)`: 7-bit text of at most `MAX_SEND_BYTES` without NUL (what
  `writing.compose` writes).
- `crlf(raw)`: every line ended by CRLF (RFC 5322 2.3).

Anything else is a `ValueError`: no server is asked."""

import re
from collections.abc import Sequence

MAX_RECIPIENTS = 50  # To and Cc together (decision 15)
MAX_SEND_BYTES = 4 * 1024 * 1024  # a draft's text of 100,000 characters, encoded
ADDRESS = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~.-]{1,64}@[A-Za-z0-9.-]{1,253}", re.ASCII)
_LINE_END = re.compile(rb"\r\n|\r|\n")


def address(value: object) -> str:
    if not isinstance(value, str) or ADDRESS.fullmatch(value) is None or "=?" in value:
        raise ValueError("an envelope address is a plain ASCII address")
    return value


def recipients_of(sender: object, recipients: Sequence[str]) -> tuple[str, list[str]]:
    """The sender and the recipients, checked."""
    checked_sender = address(sender)
    if isinstance(recipients, str) or not 0 < len(recipients) <= MAX_RECIPIENTS:
        raise ValueError("send to 1 to 50 recipients")
    checked = [address(recipient) for recipient in recipients]
    if len({one.casefold() for one in checked}) != len(checked):
        raise ValueError("a recipient is named twice")
    return checked_sender, checked


def checked_raw(raw: bytes) -> bytes:
    """`raw` if it is a mail we send (or file as sent): 7-bit text of at most
    `MAX_SEND_BYTES`, no NUL; else `ValueError`."""
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_SEND_BYTES or not raw.isascii():
        raise ValueError("a mail to send is 7-bit text of at most 4 MiB")
    if b"\0" in raw:
        raise ValueError("a mail to send holds no NUL")
    return raw


def crlf(raw: bytes) -> bytes:
    """`raw` with every line ended by CRLF (RFC 5322 2.3), as SMTP, APPEND and Gmail
    want."""
    return _LINE_END.sub(b"\r\n", raw)
