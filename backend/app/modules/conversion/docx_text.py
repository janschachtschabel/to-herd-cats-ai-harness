"""A Word file's text as Markdown (spec 2026-12-30), pure: headings by their style's
outline level, lists with their numbers, tables, text boxes, foot- and endnotes at the
end. Left out: deleted and hidden text, comments, headers and footers, pictures."""

from contextlib import suppress
from typing import IO

from app.modules.conversion import tables
from app.modules.conversion.document_text import Blocks
from app.modules.conversion.docx_numbering import Numbering
from app.modules.conversion.office_package import Package
from app.modules.conversion.office_xml import Broken, Enough, Handler
from app.modules.conversion.texts import MAX_CHARS, Markdown

_HEADINGS = {"title": 0} | {f"heading {n}": n - 1 for n in range(1, 10)}
# The signs of the fonts Wingdings and Symbol that say something; any other is a box.
_SIGNS = {0xFE: "☒", 0xFD: "☒", 0xFC: "✓", 0xFB: "✗", 0xE0: "→", 0xB7: "•", 0xA7: "•"}
_OFF = ("0", "false", "off")
_CHANGES = ("pPrChange", "rPrChange", "tblPrChange", "tcPrChange")  # what was before
_MOST_GATHERED = 4 * MAX_CHARS  # characters of one paragraph or table still open
_MOST_STYLES = 5000  # Word itself keeps at most 4,079
_LEVELS = 9  # outline levels 0 to 8 are headings, 9 is body text


class _Style:
    def __init__(self, based_on: str | None = None) -> None:
        self.based_on = based_on
        self.level: int | None = None
        self.number: str | None = None  # of its list; "0": of none
        self.depth: int | None = None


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
        elif name == "name":
            self._now.level = _HEADINGS.get(value.lower())
        elif name == "basedOn":
            self._now.based_on = value
        elif name == "outlineLvl" and value.isdecimal():
            self._now.level = int(value)
        elif name == "numId":
            self._now.number = value
        elif name == "ilvl" and value.isdecimal():
            self._now.depth = int(value)

    def of(self, style_id: str) -> _Style:
        """What the style says, or one it is based on."""
        found = _Style()
        seen: set[str] = set()
        while style_id in self.found and style_id not in seen:
            seen.add(style_id)
            style = self.found[style_id]
            found.level = style.level if found.level is None else found.level
            found.number = style.number if found.number is None else found.number
            found.depth = style.depth if found.depth is None else found.depth
            style_id = style.based_on or ""
        return found


class _Paragraph:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.style = ""
        self.level: int | None = None
        self.number: str | None = None
        self.depth: int | None = None


class _Run:
    def __init__(self) -> None:
        self.parts: list[str] = []
        self.hidden = False


class _Table:
    def __init__(self) -> None:
        self.rows: list[list[str]] = []
        self.cell: list[str] = []
        self.last: list[str] = []  # the paragraphs of the last cell that ended
        self.span = 1


class _Body(Handler):
    SKIP = frozenset({"Fallback", "delText", "instrText", "moveFrom", "tabs", "sectPr", *_CHANGES})

    def __init__(self, blocks: Blocks, styles: _Styles, numbering: Numbering) -> None:
        self.blocks = blocks
        self.styles = styles
        self.numbering = numbering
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
        elif name == "sym" and self.runs:
            self.runs[-1].parts.append(_sign(attributes.get("char", "")))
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
            paragraph.number = value
        elif name == "ilvl" and value.isdecimal():
            paragraph.depth = int(value)

    def _table_start(self, table: _Table, name: str, value: str) -> None:
        if name == "tr":
            table.rows.append([])
        elif name == "gridBefore" and table.rows and value.isdecimal():
            table.rows[-1] += [""] * min(int(value), tables.MAX_COLUMNS)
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
        elif name == "num" and self.paragraphs:
            self.paragraphs[-1].parts.append("/")  # a fraction's upper part ended
        elif name == "p" and self.paragraphs:
            self._written(self.paragraphs.pop())
        elif name == "tc" and self.tables:
            table = self.tables[-1]
            if table.rows:
                table.rows[-1] += [" ".join(table.cell), *[""] * (table.span - 1)]
            table.last, table.cell = table.cell, []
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
        style = self.styles.of(paragraph.style)
        level = paragraph.level if paragraph.level is not None else style.level
        number = paragraph.number if paragraph.number is not None else style.number
        depth = paragraph.depth if paragraph.depth is not None else style.depth or 0
        listed = number not in (None, "0")
        label = self.numbering.next(number or "", depth) if listed else ""
        if self.note:
            text, self.note = f"[{self.note}] {text}", ""
            self.blocks.paragraph(text)
        elif level is not None and level < _LEVELS:
            self.blocks.heading(f"{label} {text}", level + 1)
        elif listed:
            self.blocks.item(text, depth, label)
        else:
            self.blocks.paragraph(text)
        self._so_far()

    def _table_end(self, table: _Table) -> None:
        if self.tables:  # a table within a cell: its words, in the cell
            words = (cell for row in table.rows for cell in row if cell)
            self.tables[-1].cell.append(" ".join(words))
            return
        if len(table.rows) == 1 and len(table.rows[0]) == 1:  # a frame around a text
            for text in table.last:
                self.blocks.paragraph(text)
            self._so_far()
            return
        found = tables.written(
            table.rows,
            max_rows=tables.MAX_DOCUMENT_ROWS,
            max_cell=tables.MAX_DOCUMENT_CELL_CHARS,
        )
        self.blocks.add(found.text)
        self.blocks.truncated |= found.truncated
        self._so_far()

    def _so_far(self) -> None:
        self._gathered = 0
        if self.blocks.full:
            raise Enough


def _sign(char: str) -> str:
    try:
        return _SIGNS.get(int(char, 16) & 0xFF, "☐")
    except ValueError:
        return "☐"


def _mark(name: str, attributes: dict[str, str]) -> str:
    number = attributes.get("id", "")[:9]
    return f"E{number}" if name.startswith("endnote") else number


def from_docx(file: IO[bytes]) -> Markdown:
    package = Package(file)
    main = package.main()
    styles, numbering = _Styles(), Numbering()
    if part := package.beside(main, "styles"):
        with suppress(Broken):  # then no heading is told, the text still is
            package.read(part, styles)
    if part := package.beside(main, "numbering"):
        with suppress(Broken):  # then every list has bullets
            package.read(part, numbering)
    blocks = Blocks()
    parts = [main, package.beside(main, "footnotes"), package.beside(main, "endnotes")]
    for part in parts:
        if part is None or blocks.full:
            continue
        body = _Body(blocks, styles, numbering)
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
