"""The title a chat with the assistant gets from its first message (`hooks.py`): the first
line that says something, Markdown links as their words, cut to `CHARS` at a word."""

import re

CHARS = 80
_LINK = re.compile(r"!?\[([^\]\n]*)\]\([^)\n]*\)")
_MARKS = re.compile(r"^[#>*\-\s]+")


def chat_title(body: str) -> str | None:
    for line in body.splitlines():
        text = "".join(c if c.isprintable() else " " for c in _LINK.sub(r"\1", line))
        text = " ".join(_MARKS.sub("", text).split())
        if len(text) > CHARS:
            text = text[: CHARS - 1].rsplit(" ", 1)[0].rstrip() + "…"
        if text:
            return text
    return None
