"""The same account after a new consent (plan M10 task 14, review of task 13c).

A provider that names the account its access reaches (`provider.KnowsIdentity`;
Google: the id of the account's primary calendar) is asked at the start of every
round, before anything is read. The account keeps only a keyed digest of that name
(`CalendarAccount.identity_digest`: HMAC-SHA-256 under a key derived from
`HERD_SECRET_KEY`, over the provider and the name, length-prefixed; never the name or
address itself, never a plain hash): the first round keeps it; a later round meeting
another account raises `NotAuthorized` with `IDENTITY_CHANGED`, so the account is
`needs_reconnect` and nothing of the other account is read or written. A digest made
under `HERD_SECRET_KEY_PREVIOUS` (a key rotation, `scripts/rotate_secrets.py`) still
counts and is kept anew under the current key. Without a key there is no digest
(`KeyMissing`: the round fails with `KEY_MISSING`; an OAuth access cannot be stored
without the key anyway).

The request path that lists an account's remote calendars (`links.py`) compares too
(`differs`), and writes nothing.
"""

import hashlib
import hmac

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from pydantic import SecretStr

from app.core.config import Settings
from app.modules.calendars.sync.provider import NotAuthorized, Unavailable

IDENTITY_CHANGED = "calendar_sync.identity_changed"
KEY_MISSING = "calendar_sync.secret_key_missing"
KEY_INFO = b"to-herd-cats-ai calendar account identity v1"


class KeyMissing(Exception):
    """No `HERD_SECRET_KEY`: no digest can be made."""


def _part(data: bytes) -> bytes:
    return len(data).to_bytes(4, "big") + data


def digest(provider: str, subject: str, secret: SecretStr | None) -> bytes:
    """The keyed digest of the account `subject` at `provider`."""
    if secret is None or not secret.get_secret_value():
        raise KeyMissing()
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=KEY_INFO).derive(
        secret.get_secret_value().encode()
    )
    message = _part(provider.encode()) + _part(subject.encode())
    return hmac.new(key, message, hashlib.sha256).digest()


def _matches(kept: bytes, provider: str, subject: str, secret: SecretStr | None) -> bool:
    if secret is None or not secret.get_secret_value():
        return False
    return hmac.compare_digest(kept, digest(provider, subject, secret))


def judged(kept: bytes | None, provider: str, subject: str, settings: Settings) -> bytes | None:
    """The digest to keep now (the first, or one under the current key after a
    rotation), None when the kept one stays; `NotAuthorized` for another account."""
    try:
        current = digest(provider, subject, settings.secret_key)
    except KeyMissing:
        raise Unavailable(KEY_MISSING) from None
    if kept is None:
        return current
    if hmac.compare_digest(kept, current):
        return None
    if _matches(kept, provider, subject, settings.secret_key_previous):
        return current
    raise NotAuthorized(IDENTITY_CHANGED)


def differs(kept: bytes | None, provider: str, subject: str, settings: Settings) -> bool:
    """Whether `subject` is another account than the one kept (nothing kept: no)."""
    try:
        judged(kept, provider, subject, settings)
    except NotAuthorized:
        return True
    except Unavailable:
        return kept is not None
    return False
