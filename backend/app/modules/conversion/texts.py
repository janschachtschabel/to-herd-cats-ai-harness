"""A file's text as a page's Markdown (plan M11 decision 10, task 6; moved from `drive`
by plan M5 rest, decision 1), pure: the converters `registry.CONVERTERS` holds for
text, Markdown and HTML (Google Slides come as text, Google Docs as Markdown). Each
takes the file's bytes (UTF-8, a bad sequence as U+FFFD, a byte order mark dropped) and
gives `Markdown(text, truncated)` of at most `MAX_CHARS` characters (a page's
`wiki.models.MAX_CONTENT_CHARS`, written here so the module imports no database
model), cut at a line's end.

- Markdown stays Markdown, cleaned (`html_writer.clean`: no NUL, no control character
  but tab and line feed, U+2028/2029 as line feeds), without reference definitions of
  `data:` addresses (Google's export carries a document's pictures that way; a page
  never loads them).
- Plain text marks nothing up: every line escaped (`html_writer.markdown_text`: inline
  marks, headings, fences, quotes, tables) and the marks that act only at a line's
  start too (`-`, `+`, `=`: lists, setext underlines, rules; a leading number's `.` or
  `)`: ordered lists; review M11 R6-2), its paragraphs kept, a line break within one a
  hard break.
- HTML only through `core/html_text.to_markdown` (scripts, styles, forms and pictures
  gone; no raw HTML leaves, `<` as an entity), never kept as markup."""

import re
from typing import NamedTuple

from app.core.html_text import to_markdown
from app.core.html_writer import clean, markdown_text

MAX_CHARS = 200_000  # a page's `MAX_CONTENT_CHARS` (`tests/test_conversion_registry.py`)
_DATA_REFERENCE = re.compile(r"^ {0,3}\[[^\]\n]{1,999}\]:[ \t]*<?data:", re.IGNORECASE)
# What acts only at a line's start once inline marks are escaped: a list's bullet, a
# setext underline or rule, an ordered list's number and delimiter.
_LINE_START = re.compile(r"^(?:[-+=]|[0-9]+(?=[.)]))")


class Markdown(NamedTuple):
    text: str
    truncated: bool


def decoded(data: bytes) -> str:
    return data.decode("utf-8", errors="replace").removeprefix("﻿")


def cut(text: str, limit: int = MAX_CHARS) -> Markdown:
    """At most `limit` characters, ending at a line's end where one is near."""
    if len(text) <= limit:
        return Markdown(text, False)
    head = text[:limit]
    end = head.rfind("\n")
    return Markdown(head[: end if end > limit // 2 else limit].rstrip(), True)


def from_markdown(data: bytes) -> Markdown:
    lines = clean(decoded(data).replace("\r\n", "\n").replace("\r", "\n")).split("\n")
    kept = [line for line in lines if _DATA_REFERENCE.match(line) is None]
    return cut("\n".join(kept).strip("\n"))


def from_text(data: bytes) -> Markdown:
    text = clean(decoded(data).replace("\r\n", "\n").replace("\r", "\n"))
    paragraphs = [p for p in re.split(r"\n[ \t]*\n", text) if p.strip()]
    written = "\n\n".join(
        "\\\n".join(_plain_line(line) for line in p.strip("\n").split("\n")) for p in paragraphs
    )
    return cut(written)


def _plain_line(line: str) -> str:
    written = markdown_text(line.strip())
    start = _LINE_START.match(written)
    if start is None:
        return written
    at = start.end() if start.group().isdigit() else 0  # before the number's `.`/`)`
    return written[:at] + "\\" + written[at:]


def from_html(data: bytes) -> Markdown:
    found = to_markdown(decoded(data), limit=MAX_CHARS)
    return Markdown(found.text.strip("\n"), found.truncated)
