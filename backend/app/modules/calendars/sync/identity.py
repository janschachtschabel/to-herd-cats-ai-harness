"""The same account after a new consent (plan M10 task 14, review of task 13c).

A provider that names the account its access reaches (`provider.KnowsIdentity`;
Google: the id of the account's primary calendar) is asked at the start of every
round, before anything is read. The account keeps only a keyed digest of that name
(`CalendarAccount.identity_digest`: HMAC-SHA-256 under a key derived from
`HERD_SECRET_KEY`, over the provider and the name, length-prefixed; never the name or
address itself, never a plain hash): the first round keeps it; a later round meeting
another account raises `NotAuthorized` with `IDENTITY_CHANGED`, so the account is
`needs_reconnect` and nothing of the other account is read or written. Beside the
digest the account keeps the short fingerprint of the key it was made under
(`identity_key`, `key_print`: a keyed digest of a fixed text, never the key). A digest
made under `HERD_SECRET_KEY_PREVIOUS` (a key rotation, `scripts/rotate_secrets.py`)
still counts and is kept anew under the current key; one made under a key that is
neither current nor previous (the old key removed before the account synced again,
review R14-8) cannot be judged and is learned anew, trust on first use again
(`Judged.relearned`, audited by the caller), never `IDENTITY_CHANGED`. Without a key
there is no digest: the round fails with `KEY_MISSING` (an OAuth access cannot be
stored without the key anyway), never `IDENTITY_CHANGED`.

The request path that lists an account's remote calendars (`links.py`) compares too
(`differs`; without a key `Unavailable` with `KEY_MISSING`), and writes nothing.
"""

import hashlib
import hmac
from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from pydantic import SecretStr

from app.core.config import Settings
from app.modules.calendars.sync.models import KEY_PRINT_BYTES
from app.modules.calendars.sync.provider import NotAuthorized, Unavailable

IDENTITY_CHANGED = "calendar_sync.identity_changed"
KEY_MISSING = "calendar_sync.secret_key_missing"
KEY_INFO = b"to-herd-cats-ai calendar account identity v1"


KEY_PRINT_INFO = b"to-herd-cats-ai calendar identity key print v1"


@dataclass(frozen=True, slots=True)
class Judged:
    """What to keep now: the digest and its key's fingerprint; `relearned` when the
    kept one was made under a key neither current nor previous."""

    digest: bytes
    key: bytes
    relearned: bool = False


def _part(data: bytes) -> bytes:
    return len(data).to_bytes(4, "big") + data


def _key(secret: SecretStr | None) -> bytes | None:
    if secret is None or not secret.get_secret_value():
        return None
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=KEY_INFO).derive(
        secret.get_secret_value().encode()
    )


def _digest(key: bytes, provider: str, subject: str) -> bytes:
    message = _part(provider.encode()) + _part(subject.encode())
    return hmac.new(key, message, hashlib.sha256).digest()


def _print(key: bytes) -> bytes:
    return hmac.new(key, KEY_PRINT_INFO, hashlib.sha256).digest()[:KEY_PRINT_BYTES]


class KeyMissing(Exception):
    """No `HERD_SECRET_KEY`: no digest can be made."""


def digest(provider: str, subject: str, secret: SecretStr | None) -> bytes:
    """The keyed digest of the account `subject` at `provider` under `secret`."""
    key = _key(secret)
    if key is None:
        raise KeyMissing()
    return _digest(key, provider, subject)


def key_print(secret: SecretStr | None) -> bytes | None:
    """The short fingerprint of the digests' key under `secret` (None without one)."""
    key = _key(secret)
    return _print(key) if key is not None else None


def judged(
    kept: bytes | None, kept_key: bytes | None, provider: str, subject: str, settings: Settings
) -> Judged | None:
    """What to keep now (the first, one under the current key after a rotation, or one
    learned anew under an unknown key), None when the kept one stays; `NotAuthorized`
    for another account, `Unavailable` (`KEY_MISSING`) without a key."""
    key = _key(settings.secret_key)
    if key is None:
        raise Unavailable(KEY_MISSING)
    current = Judged(_digest(key, provider, subject), _print(key))
    if kept is None:
        return current
    if kept_key is not None and hmac.compare_digest(kept_key, current.key):
        if hmac.compare_digest(kept, current.digest):
            return None
        raise NotAuthorized(IDENTITY_CHANGED)
    previous = _key(settings.secret_key_previous)
    if (
        previous is not None
        and kept_key is not None
        and hmac.compare_digest(kept_key, _print(previous))
    ):
        if hmac.compare_digest(kept, _digest(previous, provider, subject)):
            return current
        raise NotAuthorized(IDENTITY_CHANGED)
    return Judged(current.digest, current.key, relearned=True)


def differs(
    kept: bytes | None, kept_key: bytes | None, provider: str, subject: str, settings: Settings
) -> bool:
    """Whether `subject` is another account than the one kept (nothing kept, or a
    digest under an unknown key: no); `Unavailable` (`KEY_MISSING`) without a key."""
    try:
        judged(kept, kept_key, provider, subject, settings)
    except NotAuthorized:
        return True
    return False
