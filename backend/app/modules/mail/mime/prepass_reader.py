"""The prepass's reading of lines (`prepass.py`): the stack of ends every line is held
against, the parser's calls counted as it makes them (`mime/parser.py`), and a body
passed over up to the next line that starts as an end would (`prepass_lines.py`).
Pure."""

import re

from app.modules.mail.mime.parser import FEED_BYTES
from app.modules.mail.mime.prepass_lines import Lines
from app.modules.mail.mime.problems import TOO_COSTLY, TooCostly

COMPILE_WORK = 6  # calls a character of a pattern costs to compile (`re` is Python)
WORK_BASE = 3_000_000
WORK_PER_BYTE = 0.1  # lines handed on in blocks cost no call (`tests/test_mail_size.py`)
FEED_WORK = 20  # the parser's calls per piece fed: its generators resumed
# The calls of `parser._Text`: a line read (`readline`, `_line`; the piece's
# `_complete` beside), read through `__next__` (and `_one`), and text handed on as one
# block (`__next__`).
READ_CALLS = 3
NEXT_CALLS = 2
BLOCK_CALLS = 2

# `email.feedparser.boundaryendRE`, on bytes.
BOUNDARY_END = re.compile(rb"(--)?[ \t]*(\r\n|\r|\n)?$")
BLANK = (b"\r", b"\n")


class Reader:
    def __init__(self, raw: bytes) -> None:
        self.lines = Lines(raw)
        self.ends: tuple[bytes, ...] = ()  # separators of the enclosing parts being read
        self.blank = 0  # status blocks being read (each ends at a blank line)
        self.starts: tuple[bytes, ...] = ()  # what a line an end may match starts with
        # The parser's calls per piece fed (`parser.py`).
        self.work = FEED_WORK * (len(raw) // FEED_BYTES + 1)
        self.limit = max(WORK_BASE, int(len(raw) * WORK_PER_BYTE))

    def _spend(self, work: int) -> None:
        self.work += work
        if self.work > self.limit:
            raise TooCostly(TOO_COSTLY)

    def _held(self, ends: tuple[bytes, ...], blank: int) -> None:
        self.ends, self.blank = ends, blank
        self.starts = ends + (BLANK if blank else ())

    def _read(self) -> bytes | None:
        """The parser's `readline` (two calls with `__next__` in a header block): the
        next line, or None at an end (the real one, or a line an end on the stack
        holds, which stays to be read again)."""
        line = self.lines.next()
        if line is None:
            return None
        held = line.startswith(self.starts)
        self._spend(READ_CALLS + (1 + len(self.ends) if held else 0))
        if not line:  # an end the parser pushed back as an empty line
            return None
        if held and self._ends(line):
            self.lines.push(line)
            return None
        return line

    def _ends(self, line: bytes) -> bool:
        if self.blank and line.startswith(BLANK):
            return True
        for separator in self.ends:
            if line.startswith(separator) and BOUNDARY_END.match(line, len(separator)):
                return True
        return False

    def _pass_over(self, starts: tuple[bytes, ...]) -> int:
        """`Lines.pass_over`, its compiling counted twice: the parser compiles the
        same set of ends once in its own read (re-check RC2-8-2)."""
        compiled = self.lines.compiled
        passed = self.lines.pass_over(starts)
        self._spend(2 * COMPILE_WORK * (self.lines.compiled - compiled))
        return passed

    def _drain(self) -> None:
        """The parser reading a body, a preamble-less part or an epilogue up to an end:
        handed on in blocks, a line costs a call only when it starts as an end would
        (`_ends` and every boundary's matcher). The lines between are passed over."""
        lines = self.lines
        self._spend(BLOCK_CALLS)  # the `__next__` that ends it
        while lines.back:
            line = lines.back.pop()
            self._spend(NEXT_CALLS + READ_CALLS)
            if not line:
                return
            if line.startswith(self.starts):
                self._spend(1 + len(self.ends))
                if self._ends(line):
                    lines.push(line)
                    return
        while True:
            self._pass_over(self.starts)
            held = lines.next()
            if held is None:
                return
            # The block before it (`__next__`, `_complete`), the line's own `__next__`,
            # `_complete` and `_one`, its read, `_ends` and a call per end.
            self._spend(2 * BLOCK_CALLS + 1 + READ_CALLS + 1 + len(self.ends))
            if self._ends(held):
                lines.push(held)
                return
