"""What the converter's child (`child.py`) hands back to the process that started it
(`bounded.py`), as JSON (plan M5 rest, decision 7). Pure.

`dump` writes `{"text": str, "truncated": bool}`; `load` takes back exactly that, the
text at most `max_chars` characters; anything else is `TransportError`, and the
receiver keeps no part of it."""

import json

from app.modules.conversion.texts import Markdown

FIELDS = frozenset({"text", "truncated"})


class TransportError(ValueError):
    """An answer that is not what `dump` writes."""


def dump(found: Markdown) -> bytes:
    body = {"text": found.text, "truncated": found.truncated}
    return json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode()


def load(data: bytes, *, max_chars: int) -> Markdown:
    try:
        body = json.loads(data)
    except ValueError:  # bad JSON or bad UTF-8
        raise TransportError("not JSON") from None
    if not isinstance(body, dict) or set(body) != FIELDS:
        raise TransportError("not an answer")
    text, truncated = body["text"], body["truncated"]
    if not isinstance(text, str) or not isinstance(truncated, bool) or len(text) > max_chars:
        raise TransportError("not an answer")
    return Markdown(text, truncated)
