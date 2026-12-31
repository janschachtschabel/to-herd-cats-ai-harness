"""An Excel file's worksheets as Markdown (spec 2026-12-30), pure: each visible sheet
its name as a heading and one table of the values the file holds (a formula's last
result), at most `tables.MAX_DOCUMENT_ROWS` rows and `tables.MAX_COLUMNS` columns.
Left out: hidden sheets, charts, comments, formulas."""

import re
from contextlib import suppress
from typing import IO, NamedTuple

from app.modules.conversion import tables
from app.modules.conversion.document_text import Blocks
from app.modules.conversion.number_formats import Formats, number
from app.modules.conversion.office_package import Package
from app.modules.conversion.office_xml import Broken, Enough, Handler
from app.modules.conversion.texts import Markdown

MAX_CELLS = 200_000  # of the whole file: a page holds no more characters than that
_CELL = re.compile(r"([A-Za-z]{1,3})[0-9]+")
_KEPT = tables.MAX_CELL_CHARS + 2  # characters of a cell kept, so that a cut one shows


class _Shared(NamedTuple):
    """A cell whose text stands in the file's list of shared strings."""

    place: int


type _Value = str | _Shared


class _Workbook(Handler):
    def __init__(self) -> None:
        self.sheets: list[tuple[str, str]] = []  # name, relation
        self.from_1904 = False

    def start(self, name: str, attributes: dict[str, str]) -> None:
        if name == "workbookPr":
            self.from_1904 = attributes.get("date1904", "") in ("1", "true")
        elif name == "sheet" and attributes.get("state", "visible") == "visible":
            self.sheets.append((attributes.get("name", ""), attributes.get("r:id", "")))


class _Sheet(Handler):
    SKIP = frozenset({"rPh", "sheetViews", "conditionalFormatting", "dataValidations"})

    def __init__(self, formats: Formats, from_1904: bool, cells_left: int) -> None:
        self.formats = formats
        self.from_1904 = from_1904
        self.cells_left = cells_left
        self.rows: list[dict[int, _Value]] = []
        self._column = 0
        self._first = 0  # the first column that holds anything so far
        self._formula = False
        self._cell: dict[str, str] = {}
        self._parts: list[str] | None = None
        self._size = 0

    def start(self, name: str, attributes: dict[str, str]) -> None:
        if name == "row":
            if len(self.rows) > tables.MAX_DOCUMENT_ROWS + 1 or self.cells_left <= 0:
                self.cut_short = True
                raise Enough
            self.rows.append({})
            self._column = 0
        elif name == "c":
            self._cell = attributes
            self._column = _column(attributes.get("r", "")) or self._column + 1
            self._parts, self._size, self._formula = None, 0, False
        elif name == "f":
            self._formula = True
        elif name in ("v", "t") and self._parts is None:
            self._parts = []

    def text(self, value: str) -> None:
        if self._parts is not None and self._size < _KEPT:
            self._parts.append(value[:_KEPT])
            self._size += len(value)

    def end(self, name: str) -> None:
        if name == "c" and self._parts is not None and self.rows:
            value = self._value("".join(self._parts))
            self._parts = None
            if value != "":
                self._keep(value)
            elif self._formula and self._cell.get("t", "n") == "n":
                self.cut_short = True  # nobody reckoned it: a formula without its result
        elif name == "c" and self._formula:
            self.cut_short = True
        elif name == "row" and self.rows and not self.rows[-1]:
            self.rows.pop()  # an empty row counts for nothing
        elif name == "sheetData":
            raise Enough

    def _keep(self, value: _Value) -> None:
        self._first = min(self._first or self._column, self._column)
        if self._column - self._first >= tables.MAX_COLUMNS:
            self.cut_short = True
            return
        self.rows[-1][self._column] = value
        self.cells_left -= 1

    def _value(self, stored: str) -> _Value:
        kind = self._cell.get("t", "n")
        value = stored.strip() if kind != "inlineStr" else stored
        if kind == "s":
            return _Shared(int(value)) if value.isdecimal() and len(value) < 9 else ""
        if kind == "b":
            return "TRUE" if value == "1" else "FALSE"
        if kind == "n" and value:
            shown = self.formats.style(self._cell.get("s", ""))
            return number(value, shown, from_1904=self.from_1904)
        return value  # a text, a formula's text, an ISO date, an error


class _Strings(Handler):
    """The shared strings some cell names, read no further than the last of them."""

    SKIP = frozenset({"rPh"})

    def __init__(self, wanted: set[int]) -> None:
        self.wanted = wanted
        self.found: dict[int, str] = {}
        self._last = max(wanted)
        self._place = -1
        self._parts: list[str] = []
        self._size = 0
        self._text = False

    def start(self, name: str, attributes: dict[str, str]) -> None:
        if name == "si":
            self._place += 1
            self._parts, self._size = [], 0
        elif name == "t":
            self._text = self._place in self.wanted

    def text(self, value: str) -> None:
        if self._text and self._size < _KEPT:
            self._parts.append(value[:_KEPT])
            self._size += len(value)

    def end(self, name: str) -> None:
        if name == "t":
            self._text = False
        elif name == "si":
            if self._place in self.wanted:
                self.found[self._place] = "".join(self._parts)
            if self._place >= self._last:
                raise Enough


def _column(reference: str) -> int:
    """`C7` → 3; 0 where the cell does not say."""
    found = _CELL.fullmatch(reference)
    column = 0
    for letter in found.group(1).upper() if found else "":
        column = column * 26 + ord(letter) - 64
    return column


def from_xlsx(file: IO[bytes]) -> Markdown:
    package = Package(file)
    main = package.main()
    workbook, formats, blocks = _Workbook(), Formats(), Blocks()
    package.read(main, workbook)
    if part := package.beside(main, "styles"):
        with suppress(Broken):  # then dates stay numbers
            package.read(part, formats)
    relations = package.relations(main)
    sheets: list[tuple[str, list[dict[int, _Value]]]] = []
    left = MAX_CELLS
    for name, relation in workbook.sheets:
        found = relations.get(relation)
        if found is None or found.kind != "worksheet":
            continue
        sheet = _Sheet(formats, workbook.from_1904, left)
        try:
            package.read(found.target, sheet)
        except Broken:
            blocks.truncated = True
        blocks.truncated |= sheet.cut_short
        sheets.append((name, sheet.rows))
        left = sheet.cells_left
    texts = _shared(package, main, sheets, blocks)
    for name, rows in sheets:
        table = tables.written(_plain(rows, texts), max_rows=tables.MAX_DOCUMENT_ROWS)
        if table.text and not blocks.full:
            blocks.heading(name, 2)
            blocks.add(table.text)
        blocks.truncated |= table.truncated
    return blocks.markdown()


def _shared(
    package: Package,
    main: str,
    sheets: list[tuple[str, list[dict[int, _Value]]]],
    blocks: Blocks,
) -> dict[int, str]:
    values = (value for _, rows in sheets for row in rows for value in row.values())
    wanted = {value.place for value in values if isinstance(value, _Shared)}
    part = package.beside(main, "sharedStrings")
    if not wanted or part is None:
        return {}
    strings = _Strings(wanted)
    try:
        package.read(part, strings)
    except Broken:
        blocks.truncated = True
    blocks.truncated |= strings.cut_short
    return strings.found


def _plain(rows: list[dict[int, _Value]], texts: dict[int, str]) -> list[list[str]]:
    """The rows as lists of words, beginning at the first column that holds any."""
    first = min((min(row) for row in rows if row), default=1)
    plain: list[list[str]] = []
    for row in rows:
        width = max(row, default=first) - first + 1
        cells = [""] * min(width, tables.MAX_COLUMNS + 1)
        for column, value in row.items():  # what is beyond shows that something is
            cells[min(column - first, tables.MAX_COLUMNS)] = (
                texts.get(value.place, "") if isinstance(value, _Shared) else value
            )
        plain.append(cells)
    return plain
