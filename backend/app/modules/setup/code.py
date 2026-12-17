"""The setup code (plan Einrichtungsassistent, decision 4), pure.

`code = Base32(HMAC-SHA-256(HKDF(HERD_SECRET_KEY, info), nonce))`, the first 100 bits
as four groups of five letters. Only the nonce is stored (`installation_setup`), so
every node and every start shows the same code, and neither the database nor a backup
holds anything that opens the wizard. Compared in constant time after normalising
(upper case, no spaces or dashes)."""

import base64
import hashlib
import hmac

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

KEY_INFO = b"to-herd-cats-ai setup code v1"
LETTERS = 20  # 100 bits of base32
GROUP = 5


def _key(secret_key: str) -> bytes:
    hkdf = HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=KEY_INFO)
    return hkdf.derive(secret_key.encode())


def setup_code(secret_key: str, nonce: bytes) -> str:
    """`XXXXX-XXXXX-XXXXX-XXXXX`."""
    digest = hmac.new(_key(secret_key), nonce, hashlib.sha256).digest()
    letters = base64.b32encode(digest).decode()[:LETTERS]
    return "-".join(letters[i : i + GROUP] for i in range(0, LETTERS, GROUP))


def normalised(given: str) -> str:
    return "".join(given.split()).replace("-", "").upper()


def matches(given: str, expected: str) -> bool:
    return hmac.compare_digest(
        normalised(given).encode("utf-8"), normalised(expected).encode("utf-8")
    )
