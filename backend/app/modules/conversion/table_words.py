"""The words of a PDF's table that Docling dropped (review M5 MB5-1): its table model
names a box for each cell, and a text cell of the file that lies in none of them by more
than `OVERLAP` of itself is left out without a word, a whole row at times. They still
stand on the table's cluster, so `keep_all` puts them back before the export. Pure and
of the standard library alone, like `docling_child`, which calls it; Docling's classes
are only read by their attributes (2.159.1; `tests/test_conversion_docling.py` holds
what is relied on).

- *Lost* is a text cell no cell took, by Docling's own rule, unless its words stand in
  the cells it touches that took none (there Docling reads the file itself).
- Rows and columns are where the words lie that *were* placed, not where the model's
  boxes are: a row's height the median of its words, a column's span theirs; cells that
  span several say nothing. A line within the height of a row's words (a number beside a
  text that wraps) is of that row (audit AU1-4).
- A lost word goes into a cell only where exactly one row and one column fit and that
  cell is empty. A line of lost words between two rows, each in exactly one column,
  becomes a row of its own there (or fills one the model left empty), never inside a
  cell that spans it. Nothing Docling wrote is overwritten.
- Everything else becomes one paragraph behind the table: found and read, if not in
  its place.
- At most `MAX_PAIRS` comparisons a table. Beyond, or where Docling is not as expected,
  that table stays as Docling left it and the text counts as not whole."""

import copy
from bisect import bisect
from collections.abc import Iterable
from dataclasses import dataclass, field
from statistics import median
from typing import Any

OVERLAP = 0.3  # Docling's `textcell_overlap`
MAX_PAIRS = 2_000_000

Box = tuple[float, float, float, float]  # left, top, right, bottom
Place = tuple[int, int]  # row, column


class TooManyPairs(Exception):
    """A table of more than `MAX_PAIRS` pairs of a text cell and a cell."""


@dataclass(frozen=True, slots=True)
class Word:
    """A text cell: usually a few words of one line."""

    text: str
    at: Box

    @property
    def middle(self) -> float:
        return (self.at[1] + self.at[3]) / 2

    @property
    def half(self) -> float:
        return (self.at[3] - self.at[1]) / 2


@dataclass(slots=True)
class _Seen:
    """What the placed words say of the table, and the words nobody placed."""

    rows: dict[int, float] = field(default_factory=dict)
    heights: dict[int, tuple[float, float]] = field(default_factory=dict)
    columns: dict[int, tuple[float, float]] = field(default_factory=dict)
    lost: list[Word] = field(default_factory=list)


@dataclass(slots=True)
class _Plan:
    """What is to be written: into cells as they are, and new rows (each before the row
    of that number, in order)."""

    into: dict[Place, list[str]] = field(default_factory=dict)
    added: list[tuple[int, dict[int, list[str]]]] = field(default_factory=list)
    behind: list[Word] = field(default_factory=list)


def _box(found: Any) -> Box:
    return (
        min(found.l, found.r),
        min(found.t, found.b),
        max(found.l, found.r),
        max(found.t, found.b),
    )


def _share(inner: Box, outer: Box) -> float:
    """How much of `inner` lies in `outer`."""
    width = min(inner[2], outer[2]) - max(inner[0], outer[0])
    height = min(inner[3], outer[3]) - max(inner[1], outer[1])
    area = (inner[2] - inner[0]) * (inner[3] - inner[1])
    return width * height / area if width > 0 and height > 0 and area > 0 else 0.0


def _seen(table: Any) -> _Seen:
    if not table.num_rows and table.cluster.children:
        return _Seen()  # Docling shows the text it found instead of a grid
    words = [
        Word(" ".join(cell.text.split()), _box(cell.rect.to_bounding_box()))
        for cell in table.cluster.cells
        if cell.text.strip()
    ]
    boxes = [(cell, _box(cell.bbox)) for cell in table.table_cells if cell.bbox is not None]
    if len(words) * len(boxes) > MAX_PAIRS:
        raise TooManyPairs
    rows: dict[int, list[Word]] = {}
    columns: dict[int, list[Box]] = {}
    open_words: list[tuple[Word, list[int]]] = []
    took = set()
    for word in words:
        shares = [(at, _share(word.at, box)) for at, (_, box) in enumerate(boxes)]
        own = [at for at, share in shares if share > OVERLAP]
        if not own:
            open_words.append((word, [at for at, share in shares if share > 0]))
        for at in own:
            took.add(at)
            cell = boxes[at][0]
            if cell.end_row_offset_idx - cell.start_row_offset_idx == 1:
                rows.setdefault(cell.start_row_offset_idx, []).append(word)
            if cell.end_col_offset_idx - cell.start_col_offset_idx == 1:
                columns.setdefault(cell.start_col_offset_idx, []).append(word.at)
    seen = _Seen()
    for word, touched in open_words:
        read = {part for at in touched if at not in took for part in boxes[at][0].text.split()}
        if not set(word.text.split()) <= read:
            seen.lost.append(word)
    seen.rows = {row: median(word.middle for word in placed) for row, placed in rows.items()}
    seen.heights = {
        row: (min(word.at[1] for word in placed), max(word.at[3] for word in placed))
        for row, placed in rows.items()
    }
    seen.columns = {
        column: (min(at[0] for at in places), max(at[2] for at in places))
        for column, places in columns.items()
    }
    return seen


def _lines(words: Iterable[Word]) -> list[list[Word]]:
    """As they are read: by lines, each from the left."""
    lines: list[list[Word]] = []
    for word in sorted(words, key=lambda word: word.middle):
        if lines and word.middle - lines[-1][0].middle < max(word.half, lines[-1][0].half):
            lines[-1].append(word)
        else:
            lines.append([word])
    return [sorted(line, key=lambda word: word.at[0]) for line in lines]


def _only_column(word: Word, seen: _Seen) -> int | None:
    found = [
        column
        for column, (left, right) in seen.columns.items()
        if min(right, word.at[2]) > max(left, word.at[0])
    ]
    return found[0] if len(found) == 1 else None


def _rows_of(word: Word, seen: _Seen) -> list[int]:
    """The rows whose middle the word lies at, else those it lies within."""
    at = [row for row, height in seen.rows.items() if abs(height - word.middle) < word.half]
    return at or [row for row, (top, end) in seen.heights.items() if top < word.middle < end]


class _Grid:
    """The document's table by place."""

    def __init__(self, data: Any) -> None:
        self.cells = data.table_cells
        self.at = {
            (row, column): cell
            for cell in self.cells
            for row in range(cell.start_row_offset_idx, cell.end_row_offset_idx)
            for column in range(cell.start_col_offset_idx, cell.end_col_offset_idx)
        }

    def is_open(self, place: Place) -> bool:
        """Nothing there: no cell, or an empty one of one row and one column that names
        nothing else (a `RichTableCell` holds a `ref`)."""
        cell = self.at.get(place)
        if cell is None:
            return True
        rows = cell.end_row_offset_idx - cell.start_row_offset_idx
        columns = cell.end_col_offset_idx - cell.start_col_offset_idx
        return not cell.text.strip() and rows == columns == 1 and not hasattr(cell, "ref")

    def is_split_by(self, row: int) -> bool:
        return any(c.start_row_offset_idx < row < c.end_row_offset_idx for c in self.cells)


def _planned(seen: _Seen, grid: _Grid, num_cols: int) -> _Plan:
    plan = _Plan()
    order = sorted(seen.rows)
    heights = [seen.rows[row] for row in order]
    falling = all(upper < lower for upper, lower in zip(heights, heights[1:], strict=False))
    filled: set[int] = set()

    def as_row(line: list[Word]) -> bool:
        """The line as a row of its own between the two rows it lies between."""
        found: dict[int, list[str]] = {}
        for word in line:
            column = _only_column(word, seen)
            if column is None:
                return False
            found.setdefault(column, []).append(word.text)
        next_one = bisect(heights, line[0].middle)
        if not falling or not 0 < next_one < len(order):
            return False
        upper, lower = order[next_one - 1], order[next_one]
        between = range(upper + 1, lower)
        if not all(grid.is_open((row, column)) for row in between for column in range(num_cols)):
            return False
        for row in between:
            if row not in filled:
                filled.add(row)
                plan.into.update({(row, column): texts for column, texts in found.items()})
                return True
        if grid.is_split_by(lower):
            return False
        plan.added.append((lower, found))
        return True

    for line in _lines(seen.lost):
        near = [_rows_of(word, seen) for word in line]
        if not any(near):
            if not as_row(line):
                plan.behind += line
            continue
        for word, rows in zip(line, near, strict=True):
            column = _only_column(word, seen)
            if len(rows) == 1 and column is not None and grid.is_open((rows[0], column)):
                plan.into.setdefault((rows[0], column), []).append(word.text)
            else:
                plan.behind.append(word)
    return plan


def _new_cell(pattern: Any, row: int, column: int, text: str) -> Any:
    cell = copy.copy(pattern)
    cell.text, cell.bbox = text, None
    cell.start_row_offset_idx, cell.end_row_offset_idx = row, row + 1
    cell.start_col_offset_idx, cell.end_col_offset_idx = column, column + 1
    cell.row_span = cell.col_span = 1
    cell.column_header = cell.row_header = cell.row_section = False
    return cell


def _write(plan: _Plan, grid: _Grid, pattern: Any, data: Any) -> None:
    for (row, column), texts in plan.into.items():
        cell = grid.at.get((row, column))
        if cell is None:
            data.table_cells.append(_new_cell(pattern, row, column, " ".join(texts)))
        else:
            cell.text = " ".join(texts)
    for before, found in reversed(plan.added):  # from below, so the numbers above hold
        for cell in data.table_cells:
            if cell.start_row_offset_idx >= before:
                cell.start_row_offset_idx += 1
                cell.end_row_offset_idx += 1
        for column, texts in found.items():
            data.table_cells.append(_new_cell(pattern, before, column, " ".join(texts)))
        data.num_rows += 1


def keep(table: Any, data: Any) -> list[str]:
    """The table's lost words put where they belong in `data`, the document's own table;
    the lines that have no place there."""
    seen = _seen(table)
    if not seen.lost:
        return []
    grid = _Grid(data)
    plan = _planned(seen, grid, table.num_cols)
    if plan.into or plan.added:
        _write(plan, grid, table.table_cells[0], data)
    return [" ".join(word.text for word in line) for line in _lines(plan.behind)]


def keep_all(result: Any) -> bool:
    """`keep` for every table of a conversion, what has no place as a paragraph behind
    its table; whether every table could be looked at."""
    whole = True
    shown = {id(cell): item for item in result.document.tables for cell in item.data.table_cells}
    for table in result.assembled.elements:
        if not hasattr(table, "table_cells"):
            continue
        try:
            item = next((shown[id(c)] for c in table.table_cells if id(c) in shown), None)
            if item is None:  # no grid, or not the cells we know: nowhere to put a word
                whole = whole and not _seen(table).lost
                continue
            if behind := keep(table, item.data):
                text = " ".join(behind)
                where = item.prov[0] if item.prov else None  # so its page's, written alone, too
                result.document.insert_text(
                    sibling=item, label="text", text=text, prov=where, after=True
                )
        except Exception:  # whatever a newer Docling calls otherwise: as without this step
            whole = False
    return whole
