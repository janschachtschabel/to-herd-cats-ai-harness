"""Which Google account a Drive consent reached (plan M11 decision 3, task 3).

Right after the code exchange, with no transaction open (I5), the fresh access token
asks Drive's `about.get` for the account's `permissionId` (`DriveClient.about_user`).
The connection keeps only `google_sub_hash`: `<key print>.<digest>` in hex, the digest an
HMAC-SHA-256 under a key derived from `HERD_SECRET_KEY` (HKDF, its own info) over the
length-prefixed id, the key print the first 8 bytes of an HMAC of a fixed text under
the same key; never the id itself, never a plain hash.

`judged(kept, subject)`: the hash to keep now; `OtherAccount` when the kept one names
another account. A hash under `HERD_SECRET_KEY_PREVIOUS` counts and is kept anew under
the current key; one under a key neither current nor previous (the old key gone before
the person connected again) cannot be judged and is learned anew (trust on first use,
as the calendar's identity, review M10 R14-8), audited `drive.account_identity_relearned`
(`consent.connected`, review M11 R3-6). Without a key no consent is stored at
all (`secrets.key_missing` before the flow), so `KeyMissing` is a failure here."""

import hashlib
import hmac
import uuid
from dataclasses import dataclass

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.google_api import GOOGLE_ORIGINS, GoogleAccess
from app.modules.drive.client import DRIVE_BASE, DriveClient

KEY_INFO = b"to-herd-cats-ai drive account identity v1"
PRINT_INFO = b"to-herd-cats-ai drive identity key print v1"
PRINT_BYTES = 8

# Where `subject_of` asks (tests point both at the Drive stub).
BASE = DRIVE_BASE
ORIGINS: tuple[str, ...] = GOOGLE_ORIGINS


class KeyMissing(Exception):
    """No `HERD_SECRET_KEY`: no account can be told from another."""


class OtherAccount(Exception):
    """The consent reached another Google account than the one kept."""


def _key(secret: SecretStr | None) -> bytes | None:
    if secret is None or not secret.get_secret_value():
        return None
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=KEY_INFO).derive(
        secret.get_secret_value().encode()
    )


def _hash(key: bytes, subject: str) -> str:
    data = subject.encode()
    digest = hmac.new(key, len(data).to_bytes(4, "big") + data, hashlib.sha256).hexdigest()
    return f"{_print(key)}.{digest}"


def _print(key: bytes) -> str:
    return hmac.new(key, PRINT_INFO, hashlib.sha256).digest()[:PRINT_BYTES].hex()


@dataclass(frozen=True, slots=True)
class Judged:
    sub_hash: str
    relearned: bool  # a kept hash under an unknown key was replaced unjudged (R3-6)


def judged(kept: str | None, subject: str) -> Judged:
    """The hash to keep for `subject` (see the module's docstring)."""
    settings = get_settings()
    key = _key(settings.secret_key)
    if key is None:
        raise KeyMissing()
    current = _hash(key, subject)
    if kept is None:
        return Judged(current, relearned=False)
    kept_print = kept.partition(".")[0]
    for candidate in (key, _key(settings.secret_key_previous)):
        if candidate is not None and hmac.compare_digest(kept_print, _print(candidate)):
            if hmac.compare_digest(kept, _hash(candidate, subject)):
                return Judged(current, relearned=False)
            raise OtherAccount()
    return Judged(current, relearned=True)  # made under a key that is gone: learned anew


async def subject_of(access: GoogleAccess) -> str:
    """The `permissionId` of the account `access` reaches (`google.*` errors)."""
    return await DriveClient(access, base=BASE).about_user()


def fixed_access(connector_id: uuid.UUID, token: str) -> GoogleAccess:
    """An access holding a fresh token as it is (nothing to renew: a refusal of a token
    just issued is a refusal)."""

    async def headers() -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    async def renew() -> None:
        return None

    return GoogleAccess(connector_id, "drive", headers, renew, ORIGINS)
