"""One flat pass over a mail's bytes before `email`'s parser runs (plan M11 decision
13 (1)): it refuses, with a code, any mail whose shape would make the parser do more
than its bytes. Pure; its work is one loop over the lines (bounded by `MAX_LINES`).

The pass follows the parser's own reading (`email.feedparser`): lines split at CR,
LF or CRLF; a header block runs while lines look like fields (or continue one); a
`multipart/*` part's body ends at its own or an enclosing boundary; `message/*` is
followed by the headers of the message inside; `message/delivery-status` is blocks
of headers parted by blank lines; a `multipart/digest` part without a content type
is a message. The boundary and type of a part are read by `email.message.Message`
itself from that one field, so both agree on them. Where the pass cannot tell (a
block inside a delivery status), it counts more, never less.

What it counts: fields per header block (`MAX_FIELDS`) and in all (`MAX_ALL_FIELDS`),
characters per field with its continuations (`MAX_FIELD_CHARS`), parts begun (each
boundary line, each block of a delivery status: `MAX_SEPARATORS`), nesting
(`MAX_DEPTH`) and the boundary checks the parser will make, every line against each
enclosing boundary (`MAX_CHECKS`).
"""

import email.message
import re
from email.policy import compat32
from typing import NamedTuple

from app.modules.mail.mime.problems import HEADER_LIMIT, TOO_COSTLY, TooCostly

MAX_LINES = 500_000
MAX_FIELDS = 1_000
MAX_ALL_FIELDS = 20_000
MAX_FIELD_CHARS = 10_000
MAX_SEPARATORS = 400
MAX_DEPTH = 12
# Boundary checks the parser makes: each line against each enclosing multipart.
MAX_CHECKS = 2_000_000

# `email.feedparser.headerRE`, on bytes.
_HEADER_LINE = re.compile(rb"(From |[\041-\071\073-\176]*:|[\t ])")
_CONTENT_TYPE = re.compile(rb"content-type[ \t]*:", re.IGNORECASE)


class _Level(NamedTuple):
    kind: str  # "multipart", "unmatched" (a boundary no line holds), "message", "status"
    separator: bytes  # b"--" + boundary for a multipart, else b""
    digest: bool


class _Block:
    """The header block being read."""

    def __init__(self) -> None:
        self.fields = 0
        self.chars = 0
        self.content_type: list[bytes] | None = None
        self.in_content_type = False


def check(raw: bytes) -> None:
    """Raise `TooCostly` when `raw` is beyond what the parser may be given."""
    breaks = raw.count(b"\n") + raw.count(b"\r") - raw.count(b"\r\n")
    if breaks > MAX_LINES:
        raise TooCostly(TOO_COSTLY)
    _Pass().run(raw.splitlines())


class _Pass:
    def __init__(self) -> None:
        self.stack: list[_Level] = []
        self.separators = 0
        self.all_fields = 0
        self.block: _Block | None = _Block()  # None: in a body
        self.multiparts = 0  # enclosing boundaries
        self.checks = 0

    def run(self, lines: list[bytes]) -> None:
        for line in lines:
            self.checks += self.multiparts
            if self.checks > MAX_CHECKS:
                raise TooCostly(TOO_COSTLY)
            if line[:2] == b"--" and self._boundary(line):
                continue
            if not self._in_head(line) and not line and self._in_status():
                self._separated()
                self.block = _Block()

    def _in_head(self, line: bytes) -> bool:
        """Whether `line` belongs to a header block (or ends one). A line that ends
        a block without being blank is read again by the message inside, if one
        begins (the parser pushes it back)."""
        while self.block is not None:
            if _HEADER_LINE.match(line):
                self._field(line)
                return True
            self._end_block()
            if not line:
                if self._in_status():  # a blank line parts a status's blocks
                    self._separated()
                    self.block = _Block()
                return True
        return False

    def _in_status(self) -> bool:
        return any(level.kind == "status" for level in self.stack)

    # -- boundaries --------------------------------------------------------------------

    def _boundary(self, line: bytes) -> bool:
        for index in range(len(self.stack) - 1, -1, -1):
            level = self.stack[index]
            if level.kind != "multipart" or not line.startswith(level.separator):
                continue
            rest = line[len(level.separator) :]
            if rest.rstrip(b" \t") not in (b"", b"--"):
                continue
            del self.stack[index + 1 :]
            if rest.startswith(b"--"):
                self.stack.pop()
                self.block = None
            else:
                self._separated()
                self.block = _Block()
            self.multiparts = sum(level.kind in ("multipart", "unmatched") for level in self.stack)
            return True
        return False

    def _separated(self) -> None:
        self.separators += 1
        if self.separators > MAX_SEPARATORS:
            raise TooCostly(TOO_COSTLY)

    # -- header blocks -------------------------------------------------------------------

    def _field(self, line: bytes) -> None:
        block = self.block
        assert block is not None
        if line[:1] in (b" ", b"\t"):
            block.chars += len(line)
            if block.in_content_type and block.content_type is not None:
                block.content_type.append(line)
        else:
            block.fields += 1
            self.all_fields += 1
            if block.fields > MAX_FIELDS or self.all_fields > MAX_ALL_FIELDS:
                raise TooCostly(HEADER_LIMIT)
            block.chars = len(line)
            block.in_content_type = False
            if block.content_type is None and _CONTENT_TYPE.match(line):
                block.content_type = [line]
                block.in_content_type = True
        if block.chars > MAX_FIELD_CHARS:
            raise TooCostly(HEADER_LIMIT)

    def _end_block(self) -> None:
        block = self.block
        assert block is not None
        self.block = None
        parent = self.stack[-1] if self.stack else None
        digest = parent is not None and parent.digest
        if block.content_type is None and not digest:
            return
        part = email.message.Message()
        if digest:
            part.set_default_type("message/rfc822")
        if block.content_type is not None:
            source = [line.decode("ascii", "surrogateescape") + "\n" for line in block.content_type]
            part.set_raw(*compat32.header_source_parse(source))
        kind = part.get_content_type()
        if kind == "message/delivery-status":
            self._enter(_Level("status", b"", False))
            self.block = _Block()
        elif part.get_content_maintype() == "message":
            self._enter(_Level("message", b"", False))
            self.block = _Block()
        elif part.get_content_maintype() == "multipart":
            boundary = part.get_boundary()
            if boundary is not None:
                digest = kind == "multipart/digest"
                try:
                    separator = ("--" + boundary).encode("ascii", "surrogateescape")
                except UnicodeEncodeError:  # no line can hold it: it never ends a part
                    self._enter(_Level("unmatched", b"", digest))
                    return
                self._enter(_Level("multipart", separator, digest))

    def _enter(self, level: _Level) -> None:
        self.stack.append(level)
        self.multiparts += level.kind in ("multipart", "unmatched")
        if len(self.stack) > MAX_DEPTH:
            raise TooCostly(TOO_COSTLY)
