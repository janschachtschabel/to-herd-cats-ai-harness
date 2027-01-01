"""A JPEG alone, without metadata (pure): people's pictures, pictures on whiteboards.

The browser draws a picture anew before it sends it, so a plain JPEG arrives. The server does
not decode it. It walks the file's segments and keeps those a decoder needs: tables, frame,
scans, a plain JFIF header and Adobe's colour note. Everything else goes (EXIF with place and
camera, XMP, comments, thumbnails, whatever follows the picture's end). A file that does not
walk through is no picture."""

MIME = "image/jpeg"
# Each scan costs whoever shows the picture a pass; a browser writes one, or about ten.
MAX_SCANS = 100
MAX_SEGMENTS = 1_000  # a camera writes a few dozen

_SOI, _EOI, _SOS = 0xD8, 0xD9, 0xDA
_FRAMES = frozenset({0xC0, 0xC1, 0xC2})  # baseline, extended, progressive (Huffman)
_TABLES = frozenset({0xC4, 0xDB, 0xDD})  # Huffman, quantisation, restart interval
_JFIF, _ADOBE = 0xE0, 0xEE
_METADATA = frozenset({*range(0xE0, 0xF0), 0xFE})


class NotAJpeg(ValueError):
    """No JPEG we keep."""


class TooManyPixels(ValueError):
    """More pixels a side than asked for."""


def clean(data: bytes, max_side: int) -> bytes:
    """The picture alone, at most `max_side` pixels wide and high."""
    if data[:2] != bytes((0xFF, _SOI)):
        raise NotAJpeg()
    kept = [data[:2]]
    at, framed, scans = 2, False, 0
    for _ in range(MAX_SEGMENTS):
        marker, at = _marker(data, at)
        if marker == _EOI:
            if not scans:
                raise NotAJpeg()
            return b"".join([*kept, bytes((0xFF, _EOI))])
        body = _body(data, at)
        end = at + 2 + len(body)
        if marker in _FRAMES:
            if framed:
                raise NotAJpeg()
            _check_size(body, max_side)
            framed = True
        elif marker == _SOS:
            if not framed or scans == MAX_SCANS:
                raise NotAJpeg()
            end = _scan_end(data, end)
            scans += 1
        elif marker not in _TABLES and marker not in _METADATA:
            raise NotAJpeg()
        if marker not in _METADATA or _needed(marker, body):
            kept.append(bytes((0xFF, marker)) + data[at:end])
        at = end
    raise NotAJpeg()


def _marker(data: bytes, at: int) -> tuple[int, int]:
    """The marker at `at` (fill bytes before it passed) and where its segment begins."""
    if at >= len(data) or data[at] != 0xFF:
        raise NotAJpeg()
    while at < len(data) and data[at] == 0xFF:
        at += 1
    if at >= len(data):
        raise NotAJpeg()
    return data[at], at + 1


def _body(data: bytes, at: int) -> bytes:
    length = int.from_bytes(data[at : at + 2])
    if length < 2 or at + length > len(data):
        raise NotAJpeg()
    return data[at + 2 : at + length]


def _check_size(frame: bytes, max_side: int) -> None:
    if len(frame) < 6:
        raise NotAJpeg()
    height, width = int.from_bytes(frame[1:3]), int.from_bytes(frame[3:5])
    if not height or not width:
        raise NotAJpeg()
    if max(height, width) > max_side:
        raise TooManyPixels


def _scan_end(data: bytes, at: int) -> int:
    """Where the scan's data end: at the next marker that is neither a stuffed 0xFF nor
    a restart."""
    while (at := data.find(0xFF, at)) != -1 and at + 1 < len(data):
        following = data[at + 1]
        if following != 0 and following != 0xFF and not 0xD0 <= following <= 0xD7:
            return at
        at += 1 if following == 0xFF else 2
    raise NotAJpeg()


def _needed(marker: int, body: bytes) -> bool:
    """A JFIF header without a thumbnail, and Adobe's note of how colours are stored."""
    if marker == _JFIF:
        return len(body) == 14 and body[:5] == b"JFIF\0" and body[12:] == b"\0\0"
    return marker == _ADOBE and len(body) == 12 and body[:5] == b"Adobe"
