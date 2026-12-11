"""The output side of `core/html_text.py` (plan M11 decisions 10 and 12): text written
as plain text or as Markdown, with whitespace folded, line and paragraph breaks,
containers (quotes, list items), links and fences. Pure; it never writes raw HTML (in
Markdown every character Markdown or HTML would act on is escaped, `<`, `>` and `&`
as entities, and preformatted text stays inside its fence) and never a control
character.

Every line starts with its containers' prefix: a quote's `> ` (in Markdown), a list
item's marker on its first line and as many spaces on every other, so a fence inside
an item or a quote never ends it (review R8-8). Preformatted text in Markdown is
collected and written whole once it ends: the fence longer than any run of
backticks in it, every line under the containers' prefix, a blank one too.

`Writer.write` raises `Full` once `limit` characters are written; the caller stops
there and reports `truncated` (`finish` still closes an open fence).
"""

import re
import sys

# NUL, C0 (but tab and line feed), DEL and C1 never leave; a carriage return neither.
_CONTROLS: dict[int, str | None] = {
    code: None for code in (*range(0x00, 0x20), *range(0x7F, 0xA0)) if code not in (9, 10)
}
_CONTROLS.update({0x2028: "\n", 0x2029: "\n"})
_CONTROLS.update(dict.fromkeys(range(0xD800, 0xE000), "\ufffd"))  # no lone surrogate
# What Markdown or HTML would act on, escaped by a backslash (CommonMark: any ASCII
# punctuation may be escaped); `<`, `>` and `&` as entities: GFM's autolink literal
# takes a backslash into its address and ends at `<`, which then opened raw HTML
# (review RC8-6).
_MARKDOWN = str.maketrans(
    {
        **{ch: "\\" + ch for ch in "\\`*_[]|~#!"},
        "<": "&lt;",
        ">": "&gt;",
        "&": "&amp;",
    }
)
_BACKTICKS = re.compile(r"`+")
ALLOWED_SCHEMES = ("https://", "http://", "mailto:")
# Characters a URL loses: whitespace and controls (browsers drop them inside a scheme
# or they end it), C1, the line and paragraph separators, bidi controls (review
# R8-11: an address is text that leaves too) and lone surrogates (R8-7).
_URL_DROP: dict[int, str | None] = dict.fromkeys(
    [
        *range(0x00, 0x21),
        *range(0x7F, 0xA0),
        0x061C,
        0x200E,
        0x200F,
        0x2028,
        0x2029,
        *range(0x202A, 0x202F),
        *range(0x2066, 0x206A),
        *range(0xD800, 0xE000),
    ]
)


class Full(Exception):
    """`limit` characters are written."""


def clean(value: str) -> str:
    return value.translate(_CONTROLS)


def markdown_text(value: str) -> str:
    """`value` as Markdown text that marks nothing up: cleaned, and every character
    Markdown or HTML would act on escaped as `Writer` escapes text (a Drive file's
    plain text or a table's cell, plan M11 task 6)."""
    return clean(value).translate(_MARKDOWN)


def link_target(href: str | None) -> str | None:
    """The address a link may name: `https`, `http` or `mailto` only (anything else,
    `javascript:` in any spelling included, is None), without whitespace, control,
    separator or bidi characters and with `<`, `>` and quotes percent-encoded."""
    if not href:
        return None
    url = href.translate(_URL_DROP)
    if not url.lower().startswith(ALLOWED_SCHEMES) or len(url) > 2048:
        return None
    return url.replace("<", "%3C").replace(">", "%3E").replace('"', "%22")


def _inks(value: str) -> bool:
    """Whether a written piece holds more than whitespace."""
    return bool(value) and not value.isspace()


class _Container:
    """A quote (`> `) or a list item (its marker once, then as many spaces)."""

    __slots__ = ("continued", "first", "quote", "written")

    def __init__(self, first: str, *, quote: bool) -> None:
        self.first = first
        self.continued = first if quote else " " * len(first)
        self.quote = quote
        self.written = quote


class Writer:
    def __init__(self, *, limit: int, markdown: bool) -> None:
        self.markdown = markdown
        self._limit = limit
        self._parts: list[str] = []
        self._size = 0
        self._breaks = 0  # line breaks owed before the next text (2: a paragraph)
        self._space = False  # a space owed before the next text
        self._at_line_start = True
        self.containers: list[_Container] = []
        self.preformatted = 0
        self._fenced: list[str] | None = None  # Markdown's preformatted text, collected
        self.inked = 0  # pieces written that hold more than whitespace
        # The containers' prefixes, joined once while they stay as they are (review
        # RC8-5: never asked again for every line); None after any change.
        self._steady: str | None = None
        self._marks: str | None = None

    # -- what comes out --------------------------------------------------------------

    def result(self) -> str:
        return "".join(self._parts).strip()[: self._limit]

    def mark(self) -> int:
        """Where the output stands now (`since`, `drop_since`)."""
        return len(self._parts)

    def since(self, mark: int) -> str:
        return "".join(self._parts[mark:])

    def drop_since(self, mark: int) -> None:
        dropped = self._parts[mark:]
        del self._parts[mark:]
        self._size -= sum(len(part) for part in dropped)
        self.inked -= sum(1 for part in dropped if _inks(part))

    # -- structure ---------------------------------------------------------------------

    def line(self) -> None:
        self._breaks = max(self._breaks, 1)

    def block(self) -> None:
        self._breaks = max(self._breaks, 2)

    def enter_quote(self) -> None:
        self.containers.append(_Container("> ", quote=True))
        self._steady = self._marks = None

    def enter_item(self, marker: str) -> None:
        self.line()
        self.containers.append(_Container(marker, quote=False))
        self._steady = self._marks = None

    def leave(self, *, quote: bool) -> None:
        """The innermost container of that kind ends."""
        for index in range(len(self.containers) - 1, -1, -1):
            if self.containers[index].quote == quote:
                del self.containers[index]
                self._steady = self._marks = None
                return

    @property
    def fenced(self) -> bool:
        """Whether Markdown's preformatted text is being collected (no syntax now)."""
        return self._fenced is not None

    def open_pre(self) -> None:
        self.preformatted += 1
        if self.markdown and self._fenced is None:
            self._fenced = []

    def close_pre(self) -> None:
        self.preformatted -= 1
        if not self.preformatted:
            self._write_fence()

    def finish(self) -> None:
        """Close an open fence, even beyond the limit (`result` cuts there: a fence
        cut open runs to the end, still a fence)."""
        limit, self._limit = self._limit, sys.maxsize
        try:
            self._write_fence()
        finally:
            self._limit = limit

    # -- text ----------------------------------------------------------------------------

    def text(self, data: str) -> None:
        data = clean(data)
        if self._fenced is not None:
            self._fenced.append(data)
            self._size += len(data)
            self._check()
            return
        if self.preformatted:
            self._raw_lines(data)
            return
        words = data.split()
        if not words:
            if data:
                self._space = True
            return
        if data[0].isspace():
            self._space = True
        escaped = [w.translate(_MARKDOWN) if self.markdown else w for w in words]
        self.syntax(" ".join(escaped))
        self._space = data[-1].isspace()

    def syntax(self, value: str) -> None:
        """Write `value` as it is (Markdown's own marks, or text already escaped);
        nothing while preformatted text is collected for a fence."""
        if self._fenced is not None:
            return
        self._lead()
        self._put(value)

    def _raw_lines(self, data: str) -> None:
        lines = data.split("\n")
        for number, piece in enumerate(lines):
            if number:
                self._put("\n")
                self._at_line_start = True
            if piece:
                self._lead()
                self._put(piece)

    def _write_fence(self) -> None:
        if self._fenced is None:
            return
        body = "".join(self._fenced)
        self._fenced = None
        self._size -= len(body)
        fence = fence_for(body)
        self._lead()
        self._put(fence)
        continued = "".join(c.continued for c in self.containers)
        for piece in body.split("\n"):
            self._put("\n" + ((continued + piece) if piece else continued.rstrip()))
        self._put("\n" + continued + fence)
        self.line()

    def _lead(self) -> None:
        if self._size and self._breaks:
            between = self._quote_marks() if self.markdown else ""
            self._put("\n" + (between + "\n") * (self._breaks - 1))
            self._at_line_start = True
        elif self._space and self._size and not self._at_line_start:
            self._put(" ")
        self._breaks = 0
        self._space = False
        if self._at_line_start:
            self._at_line_start = False
            lead = self._line_lead()
            if lead:
                self._put(lead)

    def _line_lead(self) -> str:
        """A line's prefix, joined once while the containers stay as they are (a
        list item writes its marker on its first line: that prefix is not kept)."""
        if self._steady is None:
            pending = any([not c.written for c in self.containers])
            lead = "".join([self._prefix(c) for c in self.containers])
            if pending:
                return lead
            self._steady = lead
        return self._steady

    def _quote_marks(self) -> str:
        """What a blank line inside quotes holds (Markdown), joined once likewise."""
        if self._marks is None:
            self._marks = "".join([c.first for c in self.containers if c.quote]).rstrip()
        return self._marks

    def _prefix(self, container: _Container) -> str:
        if container.quote:
            return container.first if self.markdown else ""
        if container.written:
            return container.continued
        container.written = True
        return container.first

    def _put(self, value: str) -> None:
        self._parts.append(value)
        self._size += len(value)
        self.inked += _inks(value)
        self._check()

    def _check(self) -> None:
        if self._size > self._limit:
            raise Full


def fence_for(content: str) -> str:
    """A fence longer than every run of backticks in `content` (at least three)."""
    longest = max((len(run) for run in _BACKTICKS.findall(content)), default=0)
    return "`" * max(3, longest + 1)
