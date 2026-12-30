"""A Word file's text as Markdown (spec 2026-12-30), pure: headings by their style's
outline level, lists, tables, text boxes, foot- and endnotes at the end. Left out:
deleted and hidden text, comments, headers and footers, pictures."""

from contextlib import suppress
from typing import IO

from app.modules.conversion import tables
from app.modules.conversion.document_text import Blocks
from app.modules.conversion.office_package import Package
from app.modules.conversion.office_xml import Broken, Enough, Handler
from app.modules.conversion.texts import MAX_CHARS, Markdown

_OFF = ("0", "false", "off")
_CHANGES = ("pPrChange", "rPrChange", "tblPrChange", "tcPrChange")  # what was before
_MOST_GATHERED = 4 * MAX_CHARS  # characters of one paragraph or table still open
_MOST_STYLES = 5000  # Word itself keeps at most 4,079
_LEVELS = 9  # outline levels 0 to 8 are headings, 9 is body text


class _Style:
    def __init__(self, based_on: str | None = None) -> None:
        self.based_on = based_on
        self.level: int | None = None
        self.listed: bool | None = None


class _Styles(Handler):
    def __init__(self) -> None:
        self.found: dict[str, _Style] = {}
        self._now = _Style()

    def start(self, name: str, attributes: dict[str, str]) -> None:
        value = attributes.get("val", "")
        if name == "style":
            if len(self.found) >= _MOST_STYLES:
                raise Enough
            self._now = self.found[attributes.get("styleId", "")] = _Style()
        elif name == "name" and value.lower() == "title":
            self._now.level = 0
        elif name == "basedOn":
            self._now.based_on = value
        elif name == "outlineLvl" and value.isdecimal():
            self._now.level = int(value)
        elif name == "numId":
            self._now.listed = value != "0"

    def of(self, style_id: str) -> tuple[int | None, bool]:
        """The outline level and whether its paragraphs are list items, inherited."""
        level: int | None = None
        listed: bool | None = None
        seen: set[str] = set()
        while style_id in self.found and style_id not in seen:
            seen.add(style_id)
            style = self.found[style_id]
            level = style.level if level is None else level
            listed = style.listed if listed is None else listed
            style_id = style.based_on or ""
        return level, bool(listed)


class _Paragraph:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.style = ""
        self.level: int | None = None
        self.listed: bool | None = None
        self.depth = 0


class _Run:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.hidden = False


class _Table:
    def __init__(self) -> None:
        self.rows: list[list[str]] = []
        self.cell: list[str] = []
        self.span = 1


class _Body(Handler):
    SKIP = frozenset({"Fallback", "delText", "instrText", "moveFrom", "tabs", "sectPr", *_CHANGES})

    def __init__(self, blocks: Blocks, styles: _Styles) -> None:
        self.blocks = blocks
        self.styles = styles
        self.paragraphs: list[_Paragraph] = []  # a text box's stands in another's
        self.runs: list[_Run] = []
        self.tables: list[_Table] = []
        self.note = ""  # the mark of the note being read
        self._text = False
        self._gathered = 0

    def start(self, name: str, attributes: dict[str, str]) -> None:
        value = attributes.get("val", "")
        if name == "t":
            self._text = True
        elif name == "r":
            self.runs.append(_Run())
        elif name == "p":
            self.paragraphs.append(_Paragraph())
        elif name in ("br", "cr") and self.runs:
            self.runs[-1].parts.append("\n")
        elif name in ("tab", "ptab") and self.runs:
            self.runs[-1].parts.append(" ")
        elif name == "noBreakHyphen" and self.runs:
            self.runs[-1].parts.append("-")
        elif name == "vanish" and self.runs:
            self.runs[-1].hidden = value not in _OFF
        elif name in ("footnoteReference", "endnoteReference") and self.runs:
            self.runs[-1].parts.append(f" [{_mark(name, attributes)}]")
        elif name in ("footnote", "endnote"):
            # The separators above the notes are notes with a type.
            self.note = "" if "type" in attributes else _mark(name, attributes)
        elif self.paragraphs:
            self._property(self.paragraphs[-1], name, value)
        if name == "tbl":
            self.tables.append(_Table())
        elif self.tables:
            self._table_start(self.tables[-1], name, value)

    def _property(self, paragraph: _Paragraph, name: str, value: str) -> None:
        if name == "pStyle":
            paragraph.style = value
        elif name == "outlineLvl" and value.isdecimal():
            paragraph.level = int(value)
        elif name == "numId":
            paragraph.listed = value != "0"
        elif name == "ilvl" and value.isdecimal():
            paragraph.depth = int(value)

    def _table_start(self, table: _Table, name: str, value: str) -> None:
        if name == "tr":
            table.rows.append([])
        elif name == "tc":
            table.cell, table.span = [], 1
        elif name == "gridSpan" and value.isdecimal():
            table.span = min(int(value), tables.MAX_COLUMNS)

    def text(self, value: str) -> None:
        if self._text and self.runs:
            self.runs[-1].parts.append(value)
            self._gathered += len(value)
            if self._gathered > _MOST_GATHERED:
                self.cut_short = True
                raise Enough

    def end(self, name: str) -> None:
        if name == "t":
            self._text = False
        elif name == "r" and self.runs:
            self._run_end(self.runs.pop())
        elif name == "p" and self.paragraphs:
            self._written(self.paragraphs.pop())
        elif name == "tc" and self.tables:
            table = self.tables[-1]
            if table.rows:
                table.rows[-1] += [" ".join(table.cell), *[""] * (table.span - 1)]
            table.cell = []
        elif name == "tbl" and self.tables:
            self._table_end(self.tables.pop())

    def finish(self) -> None:
        """Write what was still open where the stream ended early."""
        with suppress(Enough):
            while self.runs:
                self._run_end(self.runs.pop())
            while self.paragraphs:
                self._written(self.paragraphs.pop())
            while self.tables:
                table = self.tables[-1]
                if table.rows and table.cell:
                    table.rows[-1].append(" ".join(table.cell))
                self._table_end(self.tables.pop())

    def _run_end(self, run: _Run) -> None:
        if self.paragraphs and not run.hidden:
            self.paragraphs[-1].parts += run.parts

    def _written(self, paragraph: _Paragraph) -> None:
        text = "".join(paragraph.parts)
        if not text.strip():
            return
        if self.tables:
            self.tables[-1].cell.append(text)
            return
        level, listed = self.styles.of(paragraph.style)
        level = paragraph.level if paragraph.level is not None else level
        listed = paragraph.listed if paragraph.listed is not None else listed
        if self.note:
            text, self.note = f"[{self.note}] {text}", ""
            self.blocks.paragraph(text)
        elif level is not None and level < _LEVELS:
            self.blocks.heading(text, level + 1)
        elif listed:
            self.blocks.item(text, paragraph.depth)
        else:
            self.blocks.paragraph(text)
        self._so_far()

    def _table_end(self, table: _Table) -> None:
        if self.tables:  # a table within a cell: its words, in the cell
            words = (cell for row in table.rows for cell in row if cell)
            self.tables[-1].cell.append(" ".join(words))
            return
        found = tables.written(table.rows, max_rows=tables.MAX_DOCUMENT_ROWS)
        self.blocks.add(found.text)
        self.blocks.truncated |= found.truncated
        self._so_far()

    def _so_far(self) -> None:
        self._gathered = 0
        if self.blocks.full:
            raise Enough


def _mark(name: str, attributes: dict[str, str]) -> str:
    number = attributes.get("id", "")[:9]
    return f"E{number}" if name.startswith("endnote") else number


def from_docx(file: IO[bytes]) -> Markdown:
    package = Package(file)
    main = package.main()
    styles = _Styles()
    if part := package.beside(main, "styles"):
        with suppress(Broken):  # then no heading is told, the text still is
            package.read(part, styles)
    blocks = Blocks()
    parts = [main, package.beside(main, "footnotes"), package.beside(main, "endnotes")]
    for part in parts:
        if part is None or blocks.full:
            continue
        body = _Body(blocks, styles)
        try:
            package.read(part, body)
        except Broken:
            body.finish()
            if part == main and not blocks.markdown().text:
                raise  # damaged, not empty
            blocks.truncated = True
        body.finish()
        blocks.truncated |= body.cut_short
    return blocks.markdown()
