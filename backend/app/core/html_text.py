"""HTML as plain text or Markdown (plan M11 decisions 10 and 12): the only code that
imports `html.parser` (`tests/test_mail_imports.py`). Pure.

- Nothing is executed, loaded or kept as markup: `script`, `style`, `head` (it ends
  where the body begins, with or without `</head>`),
  `template`, `svg` and the other elements of `DROPPED` vanish with their content,
  images vanish (also their `alt`), attributes are never read but a link's `href`.
- A link keeps its address only for `https`, `http` and `mailto`
  (`html_writer.link_target`): "text (address)" as text, `[text](<address>)` as
  Markdown; any other link is its text alone.
- Work is counted, never timed: at most `MAX_NODES` parser events and `MAX_DEPTH`
  open elements; beyond either, or beyond `limit` characters of output, what was
  written so far comes back with `truncated`.
"""

from html.parser import HTMLParser
from typing import NamedTuple

from app.core.html_writer import Full, Writer, link_target

MAX_NODES = 200_000
MAX_DEPTH = 200

DROPPED = frozenset(
    "script style head template svg math title object embed iframe frame frameset "
    "noscript noembed noframes form button select textarea option canvas audio video "
    "applet xmp".split()
)
VOID = frozenset(
    "area base br col embed hr img input keygen link meta param source track wbr".split()
)
BLOCKS = frozenset(
    "address article aside blockquote body center dd details dialog dir div dl dt "
    "fieldset figcaption figure footer h1 h2 h3 h4 h5 h6 header hr html li main menu "
    "nav ol p pre section summary table tbody tfoot thead tr ul caption".split()
)
# Elements an opening tag of the same name (or of a block, for `p`) closes.
SELF_CLOSING = frozenset("p li dt dd tr td th".split())
# What may stand in a head; anything else, or text, ends one whose `</head>` is left out
# (HTML living standard, 13.2.6.4.4 "in head"; audit AU8-1).
IN_HEAD = frozenset(
    "base basefont bgsound head link meta noframes noscript script style template title".split()
)
HEADINGS = {f"h{n}": n for n in range(1, 7)}
EMPHASIS = {"b": "**", "strong": "**", "i": "_", "em": "_"}


class Text(NamedTuple):
    text: str
    truncated: bool


class Budget:
    """Parser events left, `MAX_NODES` unless several texts share one."""

    def __init__(self, nodes: int = MAX_NODES) -> None:
        self.left = nodes


class _Stop(Exception):
    pass


class _Open(NamedTuple):
    tag: str
    dropped: bool
    mark: int  # where the output stood when it opened
    href: str | None  # an allowed link's address
    inked: int  # the writer's `inked` when it opened (a row: whether a cell wrote text)


class _Reader(HTMLParser):
    def __init__(self, writer: Writer, budget: Budget) -> None:
        super().__init__(convert_charrefs=True)
        self.out = writer
        self.open: list[_Open] = []
        self.hidden = 0  # dropped elements open
        self.budget = budget
        self.lists: list[list[int]] = []  # per open list: [next number] or [] (bullets)

    def _count(self) -> None:
        self.budget.left -= 1
        if self.budget.left < 0:
            raise _Stop

    # -- events --------------------------------------------------------------------------

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._count()
        if self.hidden and tag not in IN_HEAD:
            self._end_head(whole=tag == "body")
        if tag in VOID:
            if not self.hidden and tag in ("br", "hr"):
                self.out.line() if tag == "br" else self.out.block()
            return
        top = self.open[-1].tag if self.open else None
        if top is not None and (
            (tag == top and tag in SELF_CLOSING) or (top == "p" and tag in BLOCKS)
        ):
            self._close_to(len(self.open) - 1)
        if len(self.open) >= MAX_DEPTH:
            raise _Stop
        dropped = tag in DROPPED
        href = None
        if not dropped and not self.hidden and tag == "a":
            href = link_target(dict(attrs).get("href"))
        mark = self.out.mark()
        if not dropped and not self.hidden:
            self._opened(tag, href)
            if tag == "a":
                mark = self.out.mark()  # after the "[" of a Markdown link
        self.open.append(_Open(tag, dropped, mark, href, self.out.inked))
        if dropped:
            self.hidden += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._count()
        if tag in VOID:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        self._count()
        for index in range(len(self.open) - 1, -1, -1):
            if self.open[index].tag == tag:
                self._close_to(index)
                return

    def handle_data(self, data: str) -> None:
        self._count()
        if self.open and self.open[-1].tag == "head" and not data.isspace():
            self._end_head()
        if not self.hidden:
            self.out.text(data)

    def handle_comment(self, data: str) -> None:
        self._count()

    def handle_decl(self, decl: str) -> None:
        self._count()

    def handle_pi(self, data: str) -> None:
        self._count()

    def unknown_decl(self, data: str) -> None:
        self._count()

    # -- structure -------------------------------------------------------------------------

    def _end_head(self, *, whole: bool = False) -> None:
        """The open head ends if it is innermost, or (`whole`, for a `body`) wherever."""
        for index in range(len(self.open) - 1, -1, -1):
            if self.open[index].tag == "head":
                self._close_to(index)
                return
            if not whole:
                return

    def _close_to(self, index: int) -> None:
        while len(self.open) > index:
            element = self.open.pop()
            if element.dropped:
                self.hidden -= 1
            elif not self.hidden:
                self._closed(element)

    def _opened(self, tag: str, href: str | None) -> None:
        out = self.out
        markdown = out.markdown
        if tag in BLOCKS:
            self._break(tag)
        if tag in HEADINGS and markdown:
            out.syntax("#" * HEADINGS[tag] + " ")
        elif tag in EMPHASIS and markdown:
            out.syntax(EMPHASIS[tag])
        elif tag in ("ul", "ol"):
            self.lists.append([1] if tag == "ol" else [])
        elif tag == "li":
            numbers = self.lists[-1] if self.lists else []
            out.enter_item(f"{numbers[0]}. " if numbers else "- ")
            if numbers:
                numbers[0] += 1
        elif tag == "blockquote":
            out.enter_quote()
        elif tag == "pre":
            out.open_pre()
        elif tag in ("td", "th") and self._cells_before():
            out.syntax(" | ")
        elif tag == "a" and href and markdown:
            out.syntax("[")

    def _cells_before(self) -> bool:
        """Whether the open row holds text yet: a count, never the row joined again
        (review R8-5: a wide row's cells would copy the row each)."""
        row = next((e for e in reversed(self.open) if e.tag == "tr"), None)
        return row is not None and self.out.inked > row.inked

    def _closed(self, element: _Open) -> None:
        out, tag = self.out, element.tag
        if tag in EMPHASIS and out.markdown:
            out.syntax(EMPHASIS[tag])
        elif tag in ("ul", "ol") and self.lists:
            self.lists.pop()
        elif tag == "li":
            out.leave(quote=False)
        elif tag == "blockquote":
            out.leave(quote=True)
        elif tag == "pre":
            out.close_pre()
        elif tag == "a" and element.href:
            self._link_closed(element)
        if tag in BLOCKS:
            self._break(tag)

    def _break(self, tag: str) -> None:
        """A line break inside lists and tables, a paragraph elsewhere."""
        if tag in ("li", "tr", "dd", "dt") or (tag in ("ul", "ol") and self.lists):
            self.out.line()
        else:
            self.out.block()

    def _link_closed(self, element: _Open) -> None:
        out, url = self.out, element.href or ""
        if out.fenced:  # inside a fence: no link, the address after its text
            out.text(f" ({url})")
            return
        shown = out.since(element.mark).strip()
        if out.markdown:
            if not shown:
                out.drop_since(element.mark - 1)  # from its "["
                out.text(url)
            else:
                out.syntax(f"](<{url}>)")
            return
        bare = url.split(":", 1)[1] if url.lower().startswith("mailto:") else url
        if shown and shown not in (url, bare):
            out.syntax(f" ({url})")
        elif not shown:
            out.text(url)


def _convert(html: str, limit: int, markdown: bool, budget: Budget | None = None) -> Text:
    writer = Writer(limit=limit, markdown=markdown)
    reader = _Reader(writer, budget or Budget())
    truncated = False
    try:
        reader.feed(html)
        reader.close()
        reader._close_to(0)
    except (_Stop, Full):
        truncated = True
    writer.finish()
    text = writer.result()
    return Text(text, truncated or len(text) > limit)


def to_text(html: str, *, limit: int, budget: Budget | None = None) -> Text:
    """`html` as plain text: blocks as paragraphs, list items with "- ", a link as
    "text (address)"; `budget` where several texts share one."""
    return _convert(html, limit, markdown=False, budget=budget)


def to_markdown(html: str, *, limit: int) -> Text:
    """`html` as Markdown: headings, emphasis, lists, quotes, fenced preformatted
    text, links as `[text](<address>)`; every other mark in the text escaped."""
    return _convert(html, limit, markdown=True)
