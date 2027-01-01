"""What a spreadsheet is made of (spec 2027-01-01), and its cells read: a value as its
column's format wants it, or a `CellProblem` that says what is wrong where."""

import re
from dataclasses import dataclass
from datetime import date, datetime

from app.modules.office.formula_text import column_letters
from app.modules.office.formulas import CellProblem, Grid, Result, work_out
from app.modules.office.signs import plain

MAX_SHEETS = 20
MAX_COLUMNS = 50
MAX_ROWS = 5_000
MAX_CELLS = 50_000
MAX_CELL_CHARS = 32_767  # Excel's own
MAX_NAME = 31
SHORTENED = 10**11  # from here Excel shows a whole number as 1.2E+11: written as text

type CellIn = str | float | bool | None

NUMBERS = frozenset({"number", "integer", "eur", "usd", "gbp", "chf"})
FORMATS = (*sorted(NUMBERS), "text", "plain", "percent", "date", "datetime")
_NUMBER = re.compile(r"[+-]?\d{1,15}(\.\d{1,15})?", re.ASCII)
_DAY = re.compile(r"\d{4}-\d\d-\d\d", re.ASCII)
_MOMENT = re.compile(r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d(:\d\d)?", re.ASCII)
_EPOCH = datetime(1899, 12, 30)
_FIRST_DAY = date(1900, 3, 1)  # before it Excel counts a day that never was
_NAME_TABOO = frozenset("[]:*?/\\")


@dataclass(frozen=True, slots=True)
class Column:
    title: str
    format: str = "text"
    total: bool = False


@dataclass(frozen=True, slots=True)
class Sheet:
    name: str
    columns: list[Column]
    rows: list[list[CellIn]]
    total_label: str = ""


class SheetProblem(ValueError):
    """A spreadsheet that cannot be made, in words for who wrote it."""


@dataclass(slots=True)
class Laid:
    """A sheet with its cells read: row 1 the titles, then the rows, then the totals."""

    sheet: Sheet
    grid: Grid
    total_row: int | None


def lay_out(sheets: list[Sheet]) -> tuple[list[Laid], dict[tuple[str, int, int], Result]]:
    """Every sheet's cells and what its formulas come to."""
    if not 1 <= len(sheets) <= MAX_SHEETS:
        raise SheetProblem(f"A spreadsheet has 1 to {MAX_SHEETS} sheets.")
    if sum(len(sheet.rows) * len(sheet.columns) for sheet in sheets) > MAX_CELLS:
        raise SheetProblem(f"A spreadsheet has at most {MAX_CELLS} cells in all its sheets.")
    names: set[str] = set()
    for sheet in sheets:
        _check_name(sheet.name, names)
        names.add(sheet.name.casefold())
    laid = [_laid(sheet) for sheet in sheets]
    return laid, work_out([one.grid for one in laid])


def _check_name(name: str, taken: set[str]) -> None:
    shown = name[:40]
    if not name.strip() or len(name) > MAX_NAME or plain(name) != name or "\n" in name:
        raise SheetProblem(f'The sheet name "{shown}" must have 1 to {MAX_NAME} characters.')
    if _NAME_TABOO & set(name) or name[0] == "'" or name[-1] == "'" or name.casefold() == "history":
        raise SheetProblem(f'The sheet name "{shown}" must not hold any of [ ] : * ? / \\ .')
    if name.casefold() in taken:
        raise SheetProblem(f'Two sheets are named "{shown}".')


def _laid(sheet: Sheet) -> Laid:
    width = len(sheet.columns)
    if not 1 <= width <= MAX_COLUMNS or len(sheet.rows) > MAX_ROWS:
        raise SheetProblem(
            f'The sheet "{sheet.name}" may have 1 to {MAX_COLUMNS} columns and at most '
            f"{MAX_ROWS} rows."
        )
    grid = Grid(sheet.name, len(sheet.rows) + 1, width)
    for at, column in enumerate(sheet.columns, start=1):
        grid.values[1, at] = _text(column.title, sheet.name, 1, at)
    for row, cells in enumerate(sheet.rows, start=2):
        if len(cells) > width:
            raise SheetProblem(
                f'Row {row} of the sheet "{sheet.name}" has {len(cells)} cells for {width} '
                "columns (row 1 is the header)."
            )
        for at, (cell, column) in enumerate(zip(cells, sheet.columns, strict=False), start=1):
            _put(grid, row, at, cell, column.format)
    return Laid(sheet, grid, _totals(sheet, grid))


def _totals(sheet: Sheet, grid: Grid) -> int | None:
    summed = [at for at, column in enumerate(sheet.columns, start=1) if column.total]
    if not summed or not sheet.rows:
        return None
    last = grid.rows
    grid.rows = last + 1
    for at in summed:
        if sheet.columns[at - 1].format not in NUMBERS:
            title = sheet.columns[at - 1].title
            raise SheetProblem(f'The column "{title}" of "{sheet.name}" is no column of amounts.')
        letters = column_letters(at)
        grid.formulas[grid.rows, at] = f"=SUM({letters}2:{letters}{last})"
    label = next((at for at in range(1, grid.columns + 1) if at not in summed), None)
    if label is not None and sheet.total_label:
        grid.values[grid.rows, label] = _text(sheet.total_label, sheet.name, grid.rows, label)
    return grid.rows


def _put(grid: Grid, row: int, column: int, cell: CellIn, shape: str) -> None:
    if cell is None or cell == "":
        return
    if isinstance(cell, str) and cell.startswith("=") and len(cell) > 1:
        grid.formulas[row, column] = cell
        return
    try:
        grid.values[row, column] = _value(cell, shape)
    except ValueError as problem:
        raise CellProblem(grid.name, row, column, str(problem)) from None


def _value(cell: str | float | bool, shape: str) -> str | float | bool:
    if isinstance(cell, int | float) and not isinstance(cell, bool):
        if not abs(cell) < 1e300:  # NaN too; a whole number may be longer than a float
            raise ValueError("this is not a number a spreadsheet can hold")
        if shape in ("date", "datetime"):
            raise ValueError("a date is written as text, like 2027-01-31")
        if isinstance(cell, int) and shape in ("text", "plain") and abs(cell) >= SHORTENED:
            return str(cell)
        if isinstance(cell, int) and abs(cell) >= 10**15:
            raise ValueError("a number keeps 15 digits; put a longer one into a text column")
        return float(cell)
    if isinstance(cell, bool) or shape in ("text", "plain"):
        return cell if isinstance(cell, bool) else _clean(cell)
    if shape in ("date", "datetime"):
        return _moment(cell.strip(), shape)
    if not _NUMBER.fullmatch(cell.strip()):
        raise ValueError(f'"{cell[:40]}" is not a number; write 1234.5, or null for an empty cell')
    return float(cell)


def _moment(written: str, shape: str) -> float:
    pattern, example = (_DAY, "2027-01-31") if shape == "date" else (_MOMENT, "2027-01-31T14:30")
    try:
        if not pattern.fullmatch(written):
            raise ValueError
        moment = datetime.fromisoformat(written)
    except ValueError:
        raise ValueError(f'"{written[:40]}" is no {shape}; write it like {example}') from None
    if moment.date() < _FIRST_DAY:
        raise ValueError("a spreadsheet knows no date before 1900-03-01; use a text column")
    passed = moment - _EPOCH
    return passed.days + passed.seconds / 86_400


def _clean(text: str) -> str:
    # An apostrophe before "=" says that the rest is text, as in a spreadsheet itself.
    text = plain(text[1:] if text.startswith("'=") else text)
    if len(text) > MAX_CELL_CHARS:
        raise ValueError(f"a cell holds at most {MAX_CELL_CHARS} characters")
    return text


def _text(text: str, sheet: str, row: int, column: int) -> str:
    try:
        return _clean(text)
    except ValueError as problem:
        raise CellProblem(sheet, row, column, str(problem)) from None
