"""Archives sealed for a place that must not read them (plan backup nach Google Drive):
a copy that leaves the installation is encrypted here first, with a recovery key only
the owners have.

The key (`new_key`): 160 random bits, written as eight groups of four Base32 characters
so a person can put it on paper; `parse_key` reads it back whatever the case, spaces or
dashes, `0`, `1` and `8` as the letters they are mistaken for.

A sealed file, `HERDBAK1`:

    magic 8 | key id 8 | salt 16 | chunk | chunk | …

Every chunk is 1 MiB of the archive (the last one what is left, maybe nothing) under
AES-256-GCM, 16 bytes longer than its content. The file's own key is HKDF-SHA-256 of the
recovery key and the salt, so a nonce never repeats under one key: it is the chunk's
number (11 bytes) and whether it is the last (1 byte). The header is authenticated with
every chunk. A changed, swapped, missing or added byte therefore fails (`Damaged`); the
key id (a digest that says nothing about the key) tells a wrong key (`WrongKey`) from
damage before anything is decrypted.

`Sealed.read_at` gives any stretch of the sealed file without the ones before it, always
the same bytes for one salt: an upload goes on where the line broke. `Opener` reads a
sealed file as it arrives and hands on a chunk only once it is proven.
"""

import base64
import binascii
import hmac
import os
import secrets
from hashlib import sha256
from typing import BinaryIO

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

MAGIC = b"HERDBAK1"
KEY_BYTES = 20
KEY_ID_BYTES = 8
SALT_BYTES = 16
HEADER_BYTES = len(MAGIC) + KEY_ID_BYTES + SALT_BYTES
CHUNK = 1024 * 1024
TAG = 16
_FILE_INFO = b"to-herd-cats-ai backup copy v1"
_ID_INFO = b"to-herd-cats-ai backup key id v1"
_MISREAD = str.maketrans({"0": "O", "1": "I", "8": "B"})


class SealingError(Exception):
    """With a fixed code, never a key or a byte of the file."""

    code = "sealing.failed"

    def __init__(self) -> None:
        super().__init__(self.code)


class KeyInvalid(SealingError):
    code = "sealing.key_invalid"


class WrongKey(SealingError):
    code = "sealing.key_wrong"


class Damaged(SealingError):
    code = "sealing.damaged"


def new_key() -> str:
    text = base64.b32encode(secrets.token_bytes(KEY_BYTES)).decode()
    return "-".join(text[i : i + 4] for i in range(0, len(text), 4))


def parse_key(text: str) -> bytes:
    plain = "".join(text.upper().replace("-", "").split()).translate(_MISREAD)
    try:
        key = base64.b32decode(plain)
    except (binascii.Error, ValueError):
        raise KeyInvalid() from None
    if len(key) != KEY_BYTES:
        raise KeyInvalid()
    return key


def key_id(key: bytes) -> bytes:
    return hmac.new(key, _ID_INFO, sha256).digest()[:KEY_ID_BYTES]


def sealed_size(size: int) -> int:
    return HEADER_BYTES + size + TAG * _chunks(size)


def plain_size(sealed: int) -> int:
    """The archive's size from the sealed file's (`Damaged` for one no archive has)."""
    body = sealed - HEADER_BYTES
    whole, rest = divmod(body, CHUNK + TAG)
    if body < TAG or 0 < rest < TAG or (rest == TAG and whole):
        raise Damaged()
    return body - TAG * (whole + (1 if rest else 0))


def _chunks(size: int) -> int:
    return max(1, -(-size // CHUNK))


def _cipher(key: bytes, salt: bytes) -> AESGCM:
    derived = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=_FILE_INFO).derive(key)
    return AESGCM(derived)


def _nonce(index: int, last: bool) -> bytes:
    return index.to_bytes(11, "big") + bytes([last])


class Sealed:
    """`source` (an open file of `plain` bytes that does not change) as it is sealed."""

    def __init__(
        self, source: BinaryIO, plain: int, key: bytes, *, salt: bytes | None = None
    ) -> None:
        self.source = source
        self.plain = plain
        self.size = sealed_size(plain)
        salt = os.urandom(SALT_BYTES) if salt is None else salt
        self.header = MAGIC + key_id(key) + salt
        self._cipher = _cipher(key, salt)
        self._last = _chunks(plain) - 1

    def read_at(self, offset: int, length: int) -> bytes:
        """At most `length` bytes of the sealed file from `offset` on."""
        end = min(offset + length, self.size)
        parts = [self.header[offset:end]] if offset < HEADER_BYTES else []
        at = max(offset, HEADER_BYTES)
        while at < end:
            index, inside = divmod(at - HEADER_BYTES, CHUNK + TAG)
            part = self._chunk(index)[inside : inside + end - at]
            parts.append(part)
            at += len(part)
        return b"".join(parts)

    def _chunk(self, index: int) -> bytes:
        self.source.seek(index * CHUNK)
        want = min(CHUNK, self.plain - index * CHUNK)
        data = self.source.read(want)
        if len(data) != want:
            raise OSError("the archive is shorter than it was")
        return self._cipher.encrypt(_nonce(index, index == self._last), data, self.header)


class Opener:
    """A sealed file read as it arrives: `feed` gives back what is proven so far,
    `finish` the rest; `WrongKey` once the header is in, `Damaged` for anything else."""

    def __init__(self, key: bytes) -> None:
        self._key = key
        self._held = bytearray()
        self._header = b""
        self._cipher: AESGCM | None = None
        self._index = 0

    def feed(self, data: bytes) -> bytes:
        self._held += data
        if self._cipher is None:
            if len(self._held) < HEADER_BYTES:
                return b""
            self._begin()
        out = []
        while len(self._held) > CHUNK + TAG:  # more follows: not the last
            out.append(self._open(CHUNK + TAG, last=False))
        return b"".join(out)

    def finish(self) -> bytes:
        if self._cipher is None:
            raise Damaged()
        return self._open(len(self._held), last=True)

    def _begin(self) -> None:
        header = bytes(self._held[:HEADER_BYTES])
        if not header.startswith(MAGIC):
            raise Damaged()
        named = header[len(MAGIC) : len(MAGIC) + KEY_ID_BYTES]
        if not hmac.compare_digest(named, key_id(self._key)):
            raise WrongKey()
        self._header = header
        self._cipher = _cipher(self._key, header[-SALT_BYTES:])
        del self._held[:HEADER_BYTES]

    def _open(self, length: int, *, last: bool) -> bytes:
        assert self._cipher is not None
        chunk = bytes(self._held[:length])
        del self._held[:length]
        nonce = _nonce(self._index, last)
        self._index += 1
        try:
            return self._cipher.decrypt(nonce, chunk, self._header)
        except (InvalidTag, ValueError):
            raise Damaged() from None
