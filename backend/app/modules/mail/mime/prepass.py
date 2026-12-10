"""One pass over a mail's bytes before `email`'s parser runs (plan M11 decision 13
(1)): it refuses, with a code, any mail whose shape would make the parser do more
than its bytes. Pure.

The pass reads a mail exactly as `email.feedparser` does (reviews R8-1 to R8-3; a
property test compares the two, `tests/test_mail_prepass.py`): lines split at CR, LF
or CRLF; a stack of ends, each enclosing boundary of a part being read and the blank
line of a delivery status block, that every line read is held against first; a
header block runs while lines look like fields (a line that ends it without being
blank is read again by the body, a "From " line at its end too); a `multipart/*`
part reads a preamble up to its first boundary, takes every boundary line that
follows a boundary as part of it (its closing form included), and reads its parts
and an epilogue; `message/*` is followed by the message inside; a delivery status is
blocks of headers parted by blank lines; a part of a `multipart/digest` without a
type is a message. A part's type and boundary are read by `email.message.Message`
under the parser's own policy (`raw.RAW`) from the same field, so both agree.

What it counts and caps: messages begun (`MAX_SEPARATORS`), nesting (`MAX_DEPTH`),
fields per header block (`MAX_FIELDS`) and in all (`MAX_ALL_FIELDS`), characters per
field with its continuations (`MAX_FIELD_CHARS`; the fields of `LIST_FIELDS`
`MAX_LIST_FIELD_CHARS`, review deviation 8) and the parser's calls as `mime/parser.py`
makes them (re-check RC8-3/RC8-4): per message begun, per line read one by one (a
header block, a preamble, a line that starts as an end would) and per end it is held
against, per block of a body handed on, per character of an address field what
`getaddresses` may spend on it (`ADDRESS_WORK`). The lines of a body in between cost
the parser no call and are passed over here by searches in C (`prepass_lines.py`), so
neither counts them. The work is capped at `WORK_BASE` or `WORK_PER_BYTE` of the
mail's size, whichever is more (`tests/test_mail_size.py`: the parser spends no more).
"""

import email.message
import re
from typing import NamedTuple

from app.modules.mail.mime.parser import FEED_BYTES
from app.modules.mail.mime.prepass_lines import Lines
from app.modules.mail.mime.problems import HEADER_LIMIT, TOO_COSTLY, TooCostly
from app.modules.mail.mime.raw import RAW

MAX_FIELDS = 1_000
MAX_ALL_FIELDS = 20_000
MAX_FIELD_CHARS = 10_000
MAX_LIST_FIELD_CHARS = 100_000
LIST_FIELDS = frozenset({b"from", b"to", b"cc", b"reply-to", b"references", b"in-reply-to"})
ADDRESS_FIELDS = frozenset({b"from", b"to", b"cc", b"reply-to"})
ADDRESS_WORK = 10  # calls `email.utils.getaddresses` may make per character (at most)
MAX_SEPARATORS = 400  # messages begun inside the root: parts, inner messages, blocks
MAX_DEPTH = 12
WORK_BASE = 3_000_000
WORK_PER_BYTE = 0.1  # lines handed on in blocks cost no call (`tests/test_mail_size.py`)
FEED_WORK = 20  # the parser's calls per piece fed: its generators resumed
# The calls of `parser._Text`: a line read (`readline`, `_line`, `_complete`), read
# through `__next__` (and `_one`), and text handed on as one block (`__next__`,
# `_complete`).
READ_CALLS = 3
NEXT_CALLS = 2
BLOCK_CALLS = 2
MESSAGE_CALLS = 200  # a message begun: its header block parsed, its type read

# `email.feedparser.headerRE` and `boundaryendRE`, on bytes.
_HEADER_LINE = re.compile(rb"(From |[\041-\071\073-\176]*:|[\t ])")
_BOUNDARY_END = re.compile(rb"(--)?[ \t]*(\r\n|\r|\n)?$")
_BLANK = (b"\r", b"\n")
_NEVER = b"\n\n"  # a separator no line holds: a boundary not in ASCII


class Measure(NamedTuple):
    """What the parser will build: messages begun inside the root, the deepest
    nesting, its work on lines, and each message's type and fields in its order."""

    parts: int
    depth: int
    work: int
    kinds: tuple[str, ...]
    fields: tuple[int, ...]


def check(raw: bytes) -> None:
    """Raise `TooCostly` when `raw` is beyond what the parser may be given."""
    measure(raw)


def measure(raw: bytes) -> Measure:
    """`raw` as the parser will read it (`TooCostly` beyond a cap)."""
    reader = _Pass(raw)
    reader.message(0, digest=False)
    return Measure(
        reader.parts, reader.deepest, reader.work, tuple(reader.kinds), tuple(reader.fields)
    )


class _Pass:
    def __init__(self, raw: bytes) -> None:
        self.lines = Lines(raw)
        self.ends: tuple[bytes, ...] = ()  # separators of the enclosing parts being read
        self.blank = 0  # status blocks being read (each ends at a blank line)
        self.starts: tuple[bytes, ...] = ()  # what a line an end may match starts with
        # The parser's calls per piece fed (`parser.py`).
        self.work = FEED_WORK * (len(raw) // FEED_BYTES + 1)
        self.limit = max(WORK_BASE, int(len(raw) * WORK_PER_BYTE))
        self.parts = -1
        self.deepest = 0
        self.all_fields = 0
        self.kinds: list[str] = []
        self.fields: list[int] = []

    # -- lines ----------------------------------------------------------------------------

    def _spend(self, work: int) -> None:
        self.work += work
        if self.work > self.limit:
            raise TooCostly(TOO_COSTLY)

    def _held(self, ends: tuple[bytes, ...], blank: int) -> None:
        self.ends, self.blank = ends, blank
        self.starts = ends + (_BLANK if blank else ())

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
        if self.blank and line.startswith(_BLANK):
            return True
        for separator in self.ends:
            if line.startswith(separator) and _BOUNDARY_END.match(line, len(separator)):
                return True
        return False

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
            lines.pass_over(self.starts)
            held = lines.next()
            if held is None:
                return
            # The block before it (`__next__`, `_complete`), the line's own `__next__`,
            # `_complete` and `_one`, its read, `_ends` and a call per end.
            self._spend(2 * BLOCK_CALLS + 1 + READ_CALLS + 1 + len(self.ends))
            if self._ends(held):
                lines.push(held)
                return

    # -- messages ---------------------------------------------------------------------------

    def message(self, depth: int, *, digest: bool) -> None:
        """The parser's `_parsegen`: one message, its headers, then its body."""
        self.parts += 1
        if self.parts > MAX_SEPARATORS or depth > MAX_DEPTH:
            raise TooCostly(TOO_COSTLY)
        self._spend(MESSAGE_CALLS)
        self.deepest = max(self.deepest, depth)
        part = self._head(digest)
        kind = part.get_content_type()
        self.kinds.append(kind)
        if kind == "message/delivery-status":
            self._status(depth)
        elif part.get_content_maintype() == "message":
            self.message(depth + 1, digest=False)
        elif part.get_content_maintype() == "multipart":
            self._multipart(depth, part.get_boundary(), digest=kind == "multipart/digest")
        else:
            self._drain()

    def _head(self, digest: bool) -> email.message.Message:
        """The header block (`_parsegen`'s loop and `_parse_headers`): fields counted
        and measured; the message the first `Content-Type` makes."""
        fields = chars = 0
        cap = MAX_FIELD_CHARS
        content_type: list[bytes] | None = None
        open_field = reading_type = addresses = False
        first = True
        unix_from: bytes | None = None  # a "From " line, pushed back when it ends the block
        while (line := self._read()) is not None:
            self._spend(NEXT_CALLS)  # read through `__next__`
            if not _HEADER_LINE.match(line):
                if not line.startswith(_BLANK):
                    self.lines.push(line)
                break
            was_first, first = first, False
            unix_from = None
            if line.startswith((b" ", b"\t")):
                if open_field:
                    chars += len(line)
                    if chars > cap:
                        raise TooCostly(HEADER_LIMIT)
                    if addresses:
                        self._spend(ADDRESS_WORK * len(line))
                    if reading_type and content_type is not None:
                        content_type.append(line)
                continue
            open_field = reading_type = addresses = False
            if line.startswith(b"From "):
                unix_from = None if was_first else line
                continue
            colon = line.find(b":")
            if colon == 0:
                continue
            fields += 1
            self.all_fields += 1
            if fields > MAX_FIELDS or self.all_fields > MAX_ALL_FIELDS:
                raise TooCostly(HEADER_LIMIT)
            name = line[:colon].lower()
            cap = MAX_LIST_FIELD_CHARS if name in LIST_FIELDS else MAX_FIELD_CHARS
            chars = len(line)
            if chars > cap:
                raise TooCostly(HEADER_LIMIT)
            addresses = name in ADDRESS_FIELDS
            if addresses:
                self._spend(ADDRESS_WORK * chars)
            open_field = True
            if content_type is None and name == b"content-type":
                content_type = [line]
                reading_type = True
        if unix_from is not None:
            self.lines.push(unix_from)
        self.fields.append(fields)
        part = email.message.Message(policy=RAW)
        if digest:
            part.set_default_type("message/rfc822")
        if content_type is not None:
            source = [line.decode("ascii", "surrogateescape") for line in content_type]
            part.set_raw(*RAW.header_source_parse(source))
        return part

    def _status(self, depth: int) -> None:
        """Blocks of headers, each ended by a blank line."""
        while True:
            self._held(self.ends, self.blank + 1)
            self.message(depth + 1, digest=False)
            self._held(self.ends, self.blank - 1)
            self._read()  # the blank line, or an end
            line = self._read()
            if line is None:
                return
            self.lines.push(line)

    def _multipart(self, depth: int, boundary: str | None, *, digest: bool) -> None:
        if boundary is None:
            self._drain()
            return
        try:
            separator = ("--" + boundary).encode("ascii", "surrogateescape")
        except UnicodeEncodeError:
            separator = _NEVER
        preamble = True
        while True:
            if preamble and not self.lines.back:  # `readline` and `boundarymatch` a line
                passed = self.lines.pass_over((*self.starts, separator))
                self._spend((READ_CALLS + 1) * passed)
            line = self._read()
            if line is None:
                break
            self._spend(1)
            found = _own(line, separator)
            if found is None:
                continue  # the preamble (or, after a part, what the parser asserts away)
            if found:
                self._drain()  # the epilogue
                return
            if preamble:
                preamble = False
                self.lines.push(line)
                continue
            while True:  # boundary lines after a boundary belong to it, its end too
                after = self._read()
                self._spend(1)
                if after is None:
                    self.lines.push(b"")  # the parser pushes its empty end back
                    break
                if _own(after, separator) is None:
                    self.lines.push(after)
                    break
            ends = self.ends
            self._held((*ends, separator), self.blank)
            self.message(depth + 1, digest=digest)
            self._held(ends, self.blank)
        if preamble:
            self._drain()


def _own(line: bytes, separator: bytes) -> bool | None:
    """None: not a boundary line of `separator`; else whether it is the closing one."""
    if not line.startswith(separator):
        return None
    found = _BOUNDARY_END.match(line, len(separator))
    return None if found is None else bool(found.group(1))
