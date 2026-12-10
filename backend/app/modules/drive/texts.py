"""A Drive file's text as a page's Markdown (plan M11 decision 10, task 6), pure: the
converters `takeover.CONVERTERS` holds for text, Markdown and HTML (Google Slides come
as text, Google Docs as Markdown). Each takes the bytes Google gave (UTF-8, a bad
sequence as U+FFFD, a byte order mark dropped) and gives `Markdown(text, truncated)`
of at most `MAX_CHARS` characters (a page's `MAX_CONTENT_CHARS`), cut at a line's end.

- Markdown stays Markdown, cleaned (`html_writer.clean`: no NUL, no control character
  but tab and line feed, U+2028/2029 as line feeds), without reference definitions of
  `data:` addresses (Google's export carries a document's pictures that way; a page
  never loads them).
- Plain text marks nothing up: every line escaped (`html_writer.markdown_text`), its
  paragraphs kept, a line break within one a hard break.
- HTML only through `core/html_text.to_markdown` (scripts, styles, forms and pictures
  gone; no raw HTML leaves, `<` as an entity), never kept as markup."""

import re
from typing import NamedTuple

from app.core.html_text import to_markdown
from app.core.html_writer import clean, markdown_text
from app.modules.wiki.models import MAX_CONTENT_CHARS

MAX_CHARS = MAX_CONTENT_CHARS
_DATA_REFERENCE = re.compile(r"^ {0,3}\[[^\]\n]{1,999}\]:[ \t]*<?data:", re.IGNORECASE)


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
        "\\\n".join(markdown_text(line.strip()) for line in p.strip("\n").split("\n"))
        for p in paragraphs
    )
    return cut(written)


def from_html(data: bytes) -> Markdown:
    found = to_markdown(decoded(data), limit=MAX_CHARS)
    return Markdown(found.text.strip("\n"), found.truncated)
