"""The cursors of a mailbox's lists (plan M11 task 12): where the next page of the
inbox, or of one search, starts. A cursor holds the provider's own cursor (an IMAP
`<uidvalidity>-<uid>`, Gmail's `p.<token>`) and is sealed to its list:
`<payload>.<mac>`, both base64url, the MAC an HMAC-SHA-256 (cut to 16 bytes) under a
key derived from `HERD_SECRET_KEY` (HKDF, its own info) over the mailbox's id, the
list (`inbox` or `search`), the search text (each length-prefixed) and the payload.

A cursor of another mailbox, list or search text, one changed by a byte, and anything
else that does not open answer alike: 422 `validation_failed` ("Invalid cursor"), as
every list's cursor does, before anything is counted or asked. Without a key none
opens (no mailbox works without one either). The provider's cursor is checked again by
the provider (`remote_ids`): the seal only keeps a cursor to the list it was made for."""

import base64
import binascii
import hashlib
import hmac
import json
import uuid

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import get_settings
from app.core.errors import ValidationFailed

KEY_INFO = b"to-herd-cats-ai mail cursor v1"
MAC_BYTES = 16
MAX_CHARS = 2048
MAX_INNER = 512  # a provider's cursor (Gmail's longest: `r.<20 digits>.<256>`)
INBOX = "inbox"
SEARCH = "search"


class InvalidCursor(ValidationFailed):
    """A cursor that does not open for this list."""

    def __init__(self) -> None:
        super().__init__("Invalid cursor", code="validation_failed")


def _key() -> bytes | None:
    secret = get_settings().secret_key
    if secret is None or not secret.get_secret_value():
        return None
    hkdf = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=KEY_INFO)
    return hkdf.derive(secret.get_secret_value().encode())


def _mac(key: bytes, mailbox_id: uuid.UUID, kind: str, text: str, payload: bytes) -> bytes:
    digest = hmac.new(key, digestmod=hashlib.sha256)
    for part in (str(mailbox_id).encode(), kind.encode(), text.encode(), payload):
        digest.update(len(part).to_bytes(4, "big") + part)
    return digest.digest()[:MAC_BYTES]


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def encode(mailbox_id: uuid.UUID, kind: str, text: str, inner: str) -> str:
    """The cursor of the next page `inner` (the provider's) of this list."""
    key = _key()
    if key is None:  # no mailbox can have been asked without one
        raise RuntimeError("no secret key to seal a cursor with")
    raw = json.dumps({"c": inner}, separators=(",", ":")).encode()
    return f"{_b64(raw)}.{_b64(_mac(key, mailbox_id, kind, text, raw))}"


def decode(mailbox_id: uuid.UUID, kind: str, text: str, cursor: str) -> str:
    """The provider's cursor sealed for this mailbox, list and text, else
    `InvalidCursor`."""
    key = _key()
    if key is None or not 0 < len(cursor) <= MAX_CHARS or not cursor.isascii():
        raise InvalidCursor()
    body, dot, mac = cursor.partition(".")
    if not dot:
        raise InvalidCursor()
    try:
        raw, given = _unb64(body), _unb64(mac)
    except (binascii.Error, ValueError):
        raise InvalidCursor() from None
    if not hmac.compare_digest(given, _mac(key, mailbox_id, kind, text, raw)):
        raise InvalidCursor()
    try:
        payload = json.loads(raw)
    except ValueError:
        raise InvalidCursor() from None
    inner = payload.get("c") if isinstance(payload, dict) else None
    if not isinstance(inner, str) or not 0 < len(inner) <= MAX_INNER:
        raise InvalidCursor()
    return inner
