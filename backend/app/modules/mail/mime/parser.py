"""`email`'s parser over a line source of our own, so that a large body costs neither
a Python call nor an object per line (review RC8-3 and RC8-4). Pure; it builds
exactly what `email.feedparser` builds from the same bytes in one feed
(`tests/test_mail_parser.py` compares the two, also fed in tiny pieces).

`email.feedparser` keeps every line of a mail as an object until a part is joined,
asks every open end of every line by a call, and reads a body line by line through
two calls: 15 million lines of a 30 MiB mail held about 1 GiB and spent 30 million
calls. Here, under the parser's own `_parsegen`, unchanged:

- the mail is fed in pieces of `FEED_BYTES`, kept as one text read by position; lines
  are split where `email` splits them (CR, LF or CRLF; a CR at the end of what was fed
  waits for the next piece);
- a line is held against the open ends (a part's boundaries, a delivery status' blank
  line) only when it starts as one of them would (`_Text._starts`, read from the
  parser's own matchers: a boundary's separator, or a line break);
- outside a header block, all text up to the next line that starts so is handed on
  as one string (every loop of the parser that iterates there only joins what it is
  given); a header block, a preamble and the lines that start so are read one by one.

`prepass.py` counts the calls this makes (`tests/test_mail_size.py`).
"""

import re
from collections.abc import Callable
from email.feedparser import (  # type: ignore[attr-defined]  # the parser's insides
    NLCRE,
    BufferedSubFile,
    BytesFeedParser,
    NeedMoreData,
)
from email.message import Message

from app.modules.mail.mime.raw import RAW

FEED_BYTES = 256 * 1024
MORE: object = NeedMoreData  # the parser's "feed me" mark

type _Matcher = Callable[[str], object]

_LINE = re.compile(r"[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+")


def parse(raw: bytes) -> Message:
    """`raw` parsed under `raw.RAW` (call only after `prepass.check`)."""
    parser = _Parser()
    for at in range(0, len(raw), FEED_BYTES):
        parser.feed(raw[at : at + FEED_BYTES])
    return parser.close()


def _next_start(starts: tuple[str, ...]) -> re.Pattern[str]:
    """A line break followed by a line that starts as one of `starts`."""
    either = "|".join(re.escape(start) for start in starts)
    return re.compile(r"(?:\r\n|\r(?!\n)|\n)(?=" + either + ")")


class _Text(BufferedSubFile):  # type: ignore[misc]  # untyped in typeshed
    """The parser's lines, read by position from the text fed so far."""

    def __init__(self) -> None:
        super().__init__()
        self.headers = True  # a header block is being read: one line at a time
        self._text = ""
        self._at = 0  # where the next line begins
        self._end = 0  # where the complete lines of `_text` end (`_complete`)
        self._waiting: list[str] = []  # pieces fed without a line break
        self._back: list[str] = []  # lines to read again (`unreadline`, ends held)
        self._starts: tuple[str, ...] = ()  # what a line an end may match starts with
        # One pattern per set of starts within this read (re-check RC2-8-2: never a
        # cache across reads; the prepass counts each set's compiling).
        self._patterns: dict[tuple[str, ...], re.Pattern[str]] = {}

    def push(self, data: str) -> None:
        if "\n" not in data and "\r" not in data:
            self._waiting.append(data)
            return
        self._text = "".join([self._text[self._at :], *self._waiting, data])
        self._waiting.clear()
        self._at = 0
        self._end = self._complete()

    def close(self) -> None:
        self._text = "".join([self._text[self._at :], *self._waiting])
        self._waiting.clear()
        self._at = 0
        self._closed = True
        self._end = self._complete()

    def unreadline(self, line: str) -> None:
        self._back.append(line)

    def push_eof_matcher(self, pred: _Matcher) -> None:
        super().push_eof_matcher(pred)
        self._starts = _starts_of(self._eofstack)

    def pop_eof_matcher(self) -> _Matcher:
        pred: _Matcher = super().pop_eof_matcher()
        self._starts = _starts_of(self._eofstack)
        return pred

    def readline(self) -> str | object:
        if self._back:
            line = self._back.pop()
        else:
            found = self._line()
            if found is None:
                return "" if self._closed else MORE
            line = found
        if line.startswith(self._starts) and self._ends(line):
            self._back.append(line)
            return ""
        return line

    def __next__(self) -> str | object:
        if self.headers or self._back or "" in self._starts:
            return self._one()
        text: str = self._text
        at = self._at
        end = self._end
        if end <= at:
            if self._closed:
                raise StopIteration
            return MORE
        if self._starts and text.startswith(self._starts, at):
            return self._one()
        found = self._next_start().search(text, at, end) if self._starts else None
        stop = found.end() if found is not None else end
        self._at = stop
        return text[at:stop]

    def _next_start(self) -> re.Pattern[str]:
        pattern = self._patterns.get(self._starts)
        if pattern is None:
            pattern = self._patterns[self._starts] = _next_start(self._starts)
        return pattern

    def _one(self) -> str | object:
        line = self.readline()
        if line == "":
            raise StopIteration
        return line

    def _ends(self, line: str) -> bool:
        return any([ateof(line) for ateof in reversed(self._eofstack)])

    def _complete(self) -> int:
        """Where the complete lines end: a CR at the end may yet be a CRLF's. Reckoned
        once per piece fed (re-check RC2-8-1: never per line read, which would search
        all the text kept for each)."""
        text = self._text
        if self._closed:
            return len(text)
        return max(text.rfind("\n"), text.rfind("\r", 0, len(text) - 1)) + 1

    def _line(self) -> str | None:
        found = _LINE.match(self._text, self._at)
        if found is None or found.end() > self._end:
            return None
        self._at = found.end()
        return found.group()


class _Parser(BytesFeedParser):
    def __init__(self) -> None:
        super().__init__(policy=RAW)
        self._input: _Text = _Text()

    def _new_message(self) -> None:
        super()._new_message()  # type: ignore[misc]
        self._input.headers = True  # `_parsegen` reads the headers next

    def _parse_headers(self, lines: list[str]) -> None:
        self._input.headers = False  # the header block has ended
        super()._parse_headers(lines)  # type: ignore[misc]


def _starts_of(matchers: list[_Matcher]) -> tuple[str, ...]:
    """What a line must start with for one of `matchers` to match it: a boundary's
    separator (`boundarymatch` asks `line.startswith(separator)` first), a line break
    for a delivery status' `NLCRE.match`; anything else, every line ("")."""
    starts: list[str] = []
    for matcher in matchers:
        if getattr(matcher, "__self__", None) is NLCRE:
            starts += ["\r", "\n"]
            continue
        code = getattr(matcher, "__code__", None)
        closure = getattr(matcher, "__closure__", None)
        if code is not None and closure and "separator" in code.co_freevars:
            separator = closure[code.co_freevars.index("separator")].cell_contents
            if isinstance(separator, str):
                starts.append(separator)
                continue
        starts.append("")
    return tuple(starts)
