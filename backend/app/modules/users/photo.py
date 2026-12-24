"""A person's picture as we keep it: a small JPEG without metadata (pure).

The browser cuts and scales the picture before it sends it, so a plain JPEG of a few
kilobytes arrives here. The server does not decode it. It walks the file's segments and
keeps those a decoder needs: tables, frame, scans, a plain JFIF header and Adobe's colour
note. Everything else goes (EXIF with place and camera, XMP, comments, thumbnails,
whatever follows the picture's end). A file that does not walk through is no picture."""

import hashlib

from app.core.errors import AppError, ValidationFailed
from app.modules.users.models import PHOTO_TAG_CHARS

PHOTO_MAX_BYTES = 256 * 1024
MAX_PIXELS_A_SIDE = 512
# Each scan costs whoever shows the picture a pass; a browser writes one, or about ten.
MAX_SCANS = 100

_SOI, _EOI, _SOS = 0xD8, 0xD9, 0xDA
_FRAMES = frozenset({0xC0, 0xC1, 0xC2})  # baseline, extended, progressive (Huffman)
_TABLES = frozenset({0xC4, 0xDB, 0xDD})  # Huffman, quantisation, restart interval
_JFIF, _ADOBE = 0xE0, 0xEE
_METADATA = frozenset({*range(0xE0, 0xF0), 0xFE})


class PhotoTypeRefused(AppError):
    status_code = 415
    code = "users.photo_type"


def tag_of(data: bytes) -> str:
    """Names this very picture (part of its address, so a browser may keep it)."""
    return hashlib.sha256(data).hexdigest()[:PHOTO_TAG_CHARS]


def clean(data: bytes) -> bytes:
    """The picture alone; `PhotoTypeRefused` for anything that is no JPEG we keep, 422
    `users.photo_too_large` for more than 512 pixels a side."""
    if data[:2] != bytes((0xFF, _SOI)):
        raise PhotoTypeRefused()
    kept = [data[:2]]
    at, framed, scans = 2, False, 0
    while True:
        marker, at = _marker(data, at)
        if marker == _EOI:
            if not scans:
                raise PhotoTypeRefused()
            return b"".join([*kept, bytes((0xFF, _EOI))])
        body = _body(data, at)
        end = at + 2 + len(body)
        if marker in _FRAMES:
            if framed:
                raise PhotoTypeRefused()
            _check_size(body)
            framed = True
        elif marker == _SOS:
            if not framed or scans == MAX_SCANS:
                raise PhotoTypeRefused()
            end = _scan_end(data, end)
            scans += 1
        elif marker not in _TABLES and marker not in _METADATA:
            raise PhotoTypeRefused()
        if marker not in _METADATA or _needed(marker, body):
            kept.append(bytes((0xFF, marker)) + data[at:end])
        at = end


def _marker(data: bytes, at: int) -> tuple[int, int]:
    """The marker at `at` (fill bytes before it passed) and where its segment begins."""
    if at >= len(data) or data[at] != 0xFF:
        raise PhotoTypeRefused()
    while at < len(data) and data[at] == 0xFF:
        at += 1
    if at >= len(data):
        raise PhotoTypeRefused()
    return data[at], at + 1


def _body(data: bytes, at: int) -> bytes:
    length = int.from_bytes(data[at : at + 2])
    if length < 2 or at + length > len(data):
        raise PhotoTypeRefused()
    return data[at + 2 : at + length]


def _check_size(frame: bytes) -> None:
    if len(frame) < 6:
        raise PhotoTypeRefused()
    height, width = int.from_bytes(frame[1:3]), int.from_bytes(frame[3:5])
    if not height or not width:
        raise PhotoTypeRefused()
    if max(height, width) > MAX_PIXELS_A_SIDE:
        raise ValidationFailed(code="users.photo_too_large")


def _scan_end(data: bytes, at: int) -> int:
    """Where the scan's data end: at the next marker that is neither a stuffed 0xFF nor
    a restart."""
    while (at := data.find(0xFF, at)) != -1 and at + 1 < len(data):
        following = data[at + 1]
        if following != 0 and following != 0xFF and not 0xD0 <= following <= 0xD7:
            return at
        at += 1 if following == 0xFF else 2
    raise PhotoTypeRefused()


def _needed(marker: int, body: bytes) -> bool:
    """A JFIF header without a thumbnail, and Adobe's note of how colours are stored."""
    if marker == _JFIF:
        return len(body) == 14 and body[:5] == b"JFIF\0" and body[12:] == b"\0\0"
    return marker == _ADOBE and len(body) == 12 and body[:5] == b"Adobe"
