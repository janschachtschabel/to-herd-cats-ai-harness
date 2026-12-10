"""Cursors of the lists that ask Google (plan M11 decision 9, task 5): a folder's content,
an account's files and the search. A cursor holds where the next page starts (Google's
page token, the number of the search's request, which connection) and is sealed:
`<payload>.<mac>`, both base64url, the MAC an HMAC-SHA-256 (cut to 16 bytes) under a
key derived from `HERD_SECRET_KEY` (HKDF, its own info) over the list's name, what it
is bound to (the person, the link or account, the path, the search text: each
length-prefixed) and the payload. A cursor of another person, list or text, one
changed by a byte, and anything else that does not open answer alike: 422
`validation_failed` ("Invalid cursor"), before anything is counted or asked. Without a
key no cursor opens (no connection works without one either). Every value a cursor
carries is checked again by its list (an account must still be one the person may
use); the seal only keeps a cursor to the list and text it was made for."""

import base64
import binascii
import hashlib
import hmac
import json
from collections.abc import Sequence
from typing import Any

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import get_settings
from app.core.errors import ValidationFailed

KEY_INFO = b"to-herd-cats-ai drive cursor v1"
MAC_BYTES = 16
MAX_CHARS = 4096


def _invalid() -> ValidationFailed:
    return ValidationFailed("Invalid cursor", code="validation_failed")


def _key() -> bytes | None:
    secret = get_settings().secret_key
    if secret is None or not secret.get_secret_value():
        return None
    hkdf = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=KEY_INFO)
    return hkdf.derive(secret.get_secret_value().encode())


def _mac(key: bytes, purpose: str, binding: Sequence[str], payload: bytes) -> bytes:
    digest = hmac.new(key, digestmod=hashlib.sha256)
    for part in (purpose.encode(), *(b.encode() for b in binding), payload):
        digest.update(len(part).to_bytes(4, "big") + part)
    return digest.digest()[:MAC_BYTES]


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def seal(purpose: str, binding: Sequence[str], payload: dict[str, Any]) -> str:
    key = _key()
    if key is None:  # no connection can have asked Google without one
        raise RuntimeError("no secret key to seal a cursor with")
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()
    return f"{_b64(raw)}.{_b64(_mac(key, purpose, binding, raw))}"


def unseal(purpose: str, binding: Sequence[str], cursor: str) -> dict[str, Any]:
    """The payload of a cursor sealed for this list and binding, else `_invalid`."""
    key = _key()
    if key is None or len(cursor) > MAX_CHARS or not cursor.isascii():
        raise _invalid()
    body, dot, mac = cursor.partition(".")
    if not dot:
        raise _invalid()
    try:
        raw, given = _unb64(body), _unb64(mac)
    except (binascii.Error, ValueError):
        raise _invalid() from None
    if not hmac.compare_digest(given, _mac(key, purpose, binding, raw)):
        raise _invalid()
    try:
        payload = json.loads(raw)
    except ValueError:
        raise _invalid() from None
    if not isinstance(payload, dict):
        raise _invalid()
    return payload


def text_of(payload: dict[str, Any], name: str, *, limit: int = 2048) -> str | None:
    """An optional text of a payload (a page token, an id); anything else `_invalid`
    (its form is checked again where it is used)."""
    value = payload.get(name)
    if value is None:
        return None
    if not isinstance(value, str) or not 0 < len(value) <= limit:
        raise _invalid()
    return value


def number_of(payload: dict[str, Any], name: str, *, below: int) -> int:
    value = payload.get(name)
    if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value < below:
        raise _invalid()
    return value
