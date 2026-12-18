"""What the converter's child (`child.py`) hands back to the process that started it
(`bounded.py`), as JSON (plan M5 rest, decision 7). Pure.

`dump` writes `{"text": str, "truncated": bool}`; `load` takes back exactly that, the
text at most `max_chars` characters; anything else is `TransportError`, and the
receiver keeps no part of it. The child is the part a hostile file may have subverted,
so its answer is read as hostile too (review M5 RA1-1, RA1-3): an answer that does not
start as `dump` writes is refused before it is parsed, nesting beyond the JSON reader's
stack (`RecursionError`) is refused like bad JSON, and so is a text that holds NUL or a
lone surrogate (neither can be stored in PostgreSQL)."""

import json

from app.modules.conversion.texts import Markdown

FIELDS = frozenset({"text", "truncated"})
START = b'{"text":'


class TransportError(ValueError):
    """An answer that is not what `dump` writes."""


def dump(found: Markdown) -> bytes:
    body = {"text": found.text, "truncated": found.truncated}
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()


def load(data: bytes, *, max_chars: int) -> Markdown:
    if not data.startswith(START):
        raise TransportError("not an answer")
    try:
        body = json.loads(data)
    except (ValueError, RecursionError):  # bad JSON, bad UTF-8 or nested too deep
        raise TransportError("not JSON") from None
    if not isinstance(body, dict) or set(body) != FIELDS:
        raise TransportError("not an answer")
    text, truncated = body["text"], body["truncated"]
    if not isinstance(text, str) or not isinstance(truncated, bool) or len(text) > max_chars:
        raise TransportError("not an answer")
    if not _storable(text):
        raise TransportError("not an answer")
    return Markdown(text, truncated)


def _storable(text: str) -> bool:
    """No NUL and no lone surrogate: text PostgreSQL stores as it is."""
    if "\x00" in text:
        return False
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True
