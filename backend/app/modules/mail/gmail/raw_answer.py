"""Gmail's raw mail inside its JSON answer (`format=raw`, review R10-2): the value of
`raw` is found in the answer's bytes, never by decoding the JSON as a whole (which
would hold the answer, its text and the value at once), and decoded slice by slice
from a `memoryview`. Callers run `span_of`, `decode` and `spool` in a worker thread
(`asyncio.to_thread`), never on the event loop: a raw mail of 25 MiB is 33 MiB of
base64.

- `span_of(body)`: where the base64url run of `raw` lies (`Span`): exactly one key
  `"raw"`, its value only `[A-Za-z0-9_-]` with at most two `=` of padding; the answer
  with that value taken out must be a JSON object whose `raw` is the empty string (so
  the key is the object's own, not text inside another value). Anything else
  `mapping.Unreadable` (`mail.protocol`).
- `decoded_length(span)`: the mail's length, known before a byte is decoded.
- `decode(body, span)` the mail's bytes (a text fetch, within its budget);
  `spool(body, span, file)` writes them into `file` in slices of `SLICE` characters
  and returns their number (`fetch_to`)."""

import base64
import binascii
import re
from typing import IO, NamedTuple

from app.modules.mail.gmail import mapping

SLICE = 4 * 1024 * 1024  # base64 characters decoded at once (a multiple of 4)
_KEY = re.compile(rb'"raw"\s*:\s*"')
_RUN = re.compile(rb"[A-Za-z0-9_-]*")
_TAIL = (0, -1, 1, 2)  # decoded bytes of a last group of 0, 1 (never), 2 or 3 characters


class Span(NamedTuple):
    """The base64url run of `raw` (without padding): `body[start:end]`."""

    start: int
    end: int


def span_of(body: bytes) -> Span:
    keys = _KEY.finditer(body)
    key = next(keys, None)
    if key is None or next(keys, None) is not None:
        raise mapping.Unreadable()
    start = key.end()
    run = _RUN.match(body, start)
    end = start if run is None else run.end()
    close = end
    while close < len(body) and close - end < 2 and body[close] == ord("="):
        close += 1
    if close >= len(body) or body[close] != ord('"') or (end - start) % 4 == 1:
        raise mapping.Unreadable()
    if mapping.json_object(body[:start] + body[close:]).get("raw") != "":
        raise mapping.Unreadable()
    return Span(start, end)


def decoded_length(span: Span) -> int:
    characters = span.end - span.start
    return characters // 4 * 3 + _TAIL[characters % 4]


def _slices(span: Span) -> list[tuple[int, int]]:
    return [(start, min(start + SLICE, span.end)) for start in range(span.start, span.end, SLICE)]


def _piece(view: memoryview, start: int, end: int) -> bytes:
    data = bytes(view[start:end])
    data += b"=" * (-len(data) % 4)
    try:
        return base64.urlsafe_b64decode(data)
    except (binascii.Error, ValueError):
        raise mapping.Unreadable() from None


def decode(body: bytes, span: Span) -> bytes:
    with memoryview(body) as view:
        return b"".join(_piece(view, start, end) for start, end in _slices(span))


def spool(body: bytes, span: Span, file: IO[bytes]) -> int:
    written = 0
    with memoryview(body) as view:
        for start, end in _slices(span):
            piece = _piece(view, start, end)
            file.write(piece)
            written += len(piece)
    return written
