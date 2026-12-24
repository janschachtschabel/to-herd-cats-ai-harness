"""Text that marks nothing up in Markdown: cleaned of control characters and escaped,
the marks that act only at a line's start too. Pure; used by `html_writer.Writer`, by
the converters of plain text and tables (`modules/conversion/`) and wherever text from
outside is only cleaned."""

import re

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
MARKDOWN = str.maketrans(
    {
        **{ch: "\\" + ch for ch in "\\`*_[]|~#!"},
        "<": "&lt;",
        ">": "&gt;",
        "&": "&amp;",
    }
)
# What acts only at a line's start once inline marks are escaped: a list's bullet, a
# setext underline or rule, an ordered list's number and delimiter.
_LINE_START = re.compile(r"[-+=]|([0-9]+)(?=[.)])")
LINE_STARTS = frozenset("-+=0123456789")


def clean(value: str) -> str:
    return value.translate(_CONTROLS)


def markdown_text(value: str) -> str:
    """`value` as Markdown text that marks nothing up inside a line: cleaned and escaped
    (a Drive file's plain text or a table's cell, plan M11 task 6)."""
    return value.translate(_CONTROLS).translate(MARKDOWN)


def line_start(value: str) -> str:
    """Escaped text that begins a line, so that it opens no list, setext underline or
    rule either (reviews M11 R6-2, audit AU8)."""
    if not value or value[0] not in LINE_STARTS:  # nearly every line: no call
        return value
    start = _LINE_START.match(value)
    if start is None:
        return value
    at = start.end() if start.group(1) else 0  # before the number's `.` or `)`
    return value[:at] + "\\" + value[at:]
