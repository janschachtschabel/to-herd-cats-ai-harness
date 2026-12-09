"""The output side of `core/html_text.py` (plan M11 decisions 10 and 12): text written
as plain text or as Markdown, with whitespace folded, line and paragraph breaks,
prefixes (quotes, list items), links and fences. Pure; it never writes raw HTML (in
Markdown every character Markdown or HTML would act on is escaped) and never a
control character.

`Writer.write` raises `Full` once `limit` characters are written; the caller stops
there and reports `truncated`.
"""

import re

# NUL, C0 (but tab and line feed), DEL and C1 never leave; a carriage return neither.
_CONTROLS: dict[int, str | None] = {
    code: None for code in (*range(0x00, 0x20), *range(0x7F, 0xA0)) if code not in (9, 10)
}
_CONTROLS.update({0x2028: "\n", 0x2029: "\n"})
# What Markdown or HTML would act on, escaped by a backslash (CommonMark: any ASCII
# punctuation may be escaped).
_MARKDOWN = str.maketrans({ch: "\\" + ch for ch in "\\`*_[]<>|~#!&"})
_BACKTICKS = re.compile(r"`+")
ALLOWED_SCHEMES = ("https://", "http://", "mailto:")
# Characters a URL loses (browsers drop them inside a scheme) or that end it.
_URL_DROP: dict[int, str | None] = {code: None for code in (*range(0x00, 0x21), 0x7F)}


def _inks(value: str) -> bool:
    """Whether a written piece holds more than whitespace."""
    return bool(value) and not value.isspace()


class Full(Exception):
    """`limit` characters are written."""


def clean(value: str) -> str:
    return value.translate(_CONTROLS)


def link_target(href: str | None) -> str | None:
    """The address a link may name: `https`, `http` or `mailto` only (anything else,
    `javascript:` in any spelling included, is None), without whitespace or control
    characters and with `<`, `>` and quotes percent-encoded."""
    if not href:
        return None
    url = href.translate(_URL_DROP)
    if not url.lower().startswith(ALLOWED_SCHEMES) or len(url) > 2048:
        return None
    return url.replace("<", "%3C").replace(">", "%3E").replace('"', "%22")


class Writer:
    def __init__(self, *, limit: int, markdown: bool) -> None:
        self.markdown = markdown
        self._limit = limit
        self._parts: list[str] = []
        self._size = 0
        self._breaks = 0  # line breaks owed before the next text (2: a paragraph)
        self._space = False  # a space owed before the next text
        self._at_line_start = True
        self.prefixes: list[str] = []  # "> " per quote, indentation per list
        self._marker = ""  # a list item's marker, written once on its first line
        self.preformatted = 0
        self.inked = 0  # pieces written that hold more than whitespace (`inked_since`)

    # -- what comes out --------------------------------------------------------------

    def result(self) -> str:
        return "".join(self._parts).strip()[: self._limit]

    def mark(self) -> int:
        """Where the output stands now (`since`, `insert`)."""
        return len(self._parts)

    def since(self, mark: int) -> str:
        return "".join(self._parts[mark:])

    def drop_since(self, mark: int) -> None:
        dropped = self._parts[mark:]
        del self._parts[mark:]
        self._size -= sum(len(part) for part in dropped)
        self.inked -= sum(1 for part in dropped if _inks(part))

    def insert(self, mark: int, value: str) -> None:
        self._parts.insert(mark, value)
        self._size += len(value)
        self.inked += _inks(value)
        self._check()

    # -- structure ---------------------------------------------------------------------

    def line(self) -> None:
        self._breaks = max(self._breaks, 1)

    def block(self) -> None:
        self._breaks = max(self._breaks, 2)

    def item(self, marker: str) -> None:
        self.line()
        self._marker = marker

    # -- text ----------------------------------------------------------------------------

    def text(self, data: str) -> None:
        data = clean(data)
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
        """Write `value` as it is (Markdown's own marks, or text already escaped)."""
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

    def _lead(self) -> None:
        if self._size and self._breaks:
            quoted = "".join(p for p in self.prefixes if p == "> ").rstrip()
            between = quoted if self.markdown else ""
            self._put("\n" + (between + "\n") * (self._breaks - 1))
            self._at_line_start = True
        elif self._space and self._size and not self._at_line_start:
            self._put(" ")
        self._breaks = 0
        self._space = False
        if self._at_line_start:
            self._at_line_start = False
            lead = "".join(self.prefixes) + self._marker
            self._marker = ""
            if lead and self.markdown:
                self._put(lead)
            elif lead:
                self._put(lead.replace("> ", ""))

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
