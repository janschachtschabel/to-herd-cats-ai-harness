"""The lines of a mail as `email.feedparser` splits them (at CR, LF or CRLF), read by
`prepass.py` one at a time or passed over to the next line that starts as an end
would (review RC8-3): what the parser hands on in blocks (`mime/parser.py`), the
prepass passes over by searches in C, so neither spends a call on such a line. Pure.
"""

import re
from functools import cache

_LINE = re.compile(rb"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+")
_BREAKS = (b"\r", b"\n")


@cache
def _next_start(starts: tuple[bytes, ...]) -> re.Pattern[bytes]:
    """A line break after which a line starts with one of `starts`."""
    either = b"|".join(re.escape(start) for start in starts)
    return re.compile(rb"(?:\r\n|\r(?!\n)|\n)(?=" + either + rb")")


class Lines:
    """`raw` from `pos` on, after the lines pushed back (`back`, the last first)."""

    def __init__(self, raw: bytes) -> None:
        self.raw = raw
        self.pos = 0
        self.back: list[bytes] = []

    def next(self) -> bytes | None:
        """The next line, or None at the end of the mail."""
        if self.back:
            return self.back.pop()
        found = _LINE.match(self.raw, self.pos)
        if found is None:
            return None
        self.pos = found.end()
        return found.group()

    def push(self, line: bytes) -> None:
        self.back.append(line)

    def pass_over(self, starts: tuple[bytes, ...]) -> int:
        """Pass over the lines (none pushed back) up to the next that starts with one of
        `starts` (an empty tuple: to the end); how many were passed."""
        raw, begin = self.raw, self.pos
        if starts and raw.startswith(starts, begin):
            return 0
        found = _next_start(starts).search(raw, begin) if starts else None
        end = found.end() if found is not None else len(raw)
        self.pos = end
        return _count(raw, begin, end)


def _count(raw: bytes, begin: int, end: int) -> int:
    """Lines in `raw[begin:end]` (whole lines, the last may lack its break)."""
    if end <= begin:
        return 0
    breaks = raw.count(b"\n", begin, end) + raw.count(b"\r", begin, end)
    breaks -= raw.count(b"\r\n", begin, end)
    return breaks + (0 if raw.endswith(_BREAKS, begin, end) else 1)
