"""A spreadsheet as a page's table (plan M11 decision 10, task 6; moved from `drive` by
plan M5 rest, decision 1), pure: a CSV file or Google's CSV export of a Sheets file
(its first sheet) as one Markdown table, the first row its
head, at most `MAX_ROWS` (500) rows below it and `MAX_COLUMNS` (50) columns; each cell
cleaned and escaped (`markdown_escape.markdown_text`: `|` too), a line break in a cell a
space. More rows or columns, a field beyond the reader's size or text the CSV reader
refuses end the table there, and a cell cut at `MAX_CELL_CHARS` loses its rest:
`truncated` (review M5 RA1-7).

A CSV file's delimiter is `,`, `;` or a tab, whichever its first line holds most often
outside quotes (`delimiter_of`, at most `SCAN_CHARS` characters read; a tie or none:
the earlier of `,`, `;`, tab), as German spreadsheets write `;` with decimal commas.
Google's export of a Sheets file is always comma-separated (`from_sheet`)."""

import csv
import io

from app.core.markdown_escape import markdown_text
from app.modules.conversion.texts import Markdown, cut, decoded

MAX_ROWS = 500
MAX_DOCUMENT_ROWS = 2000  # of a table in an Office file, a worksheet included
MAX_COLUMNS = 50
MAX_CELL_CHARS = 1000
MAX_DOCUMENT_CELL_CHARS = 10_000  # of a cell in Word, where tables lay out text
SCAN_CHARS = 64 * 1024  # of the first line, for its delimiter
DELIMITERS = (",", ";", "\t")


def delimiter_of(text: str) -> str:
    """The delimiter the first line (up to its end outside quotes) holds most often
    outside quotes; one pass over at most `SCAN_CHARS` characters."""
    counts = dict.fromkeys(DELIMITERS, 0)
    quoted = False
    for char in text[:SCAN_CHARS]:
        if char == '"':
            quoted = not quoted
        elif quoted:
            continue
        elif char in "\r\n":
            break
        elif char in counts:
            counts[char] += 1
    return max(DELIMITERS, key=lambda d: counts[d])  # the first of a tie


def _cell(value: str, most: int) -> tuple[str, bool]:
    """The cell as written, and whether something of it was cut away."""
    flat = " ".join(value[: most + 1].split())
    rest = value[most + 1 :]
    lost = len(flat) > most or (rest != "" and not rest.isspace())
    return markdown_text(flat[:most]), lost


def _row(cells: list[str], width: int) -> str:
    return "| " + " | ".join(cells + [""] * (width - len(cells))) + " |"


def from_csv(data: bytes) -> Markdown:
    text = decoded(data)
    return _table(text, delimiter_of(text))


def from_sheet(data: bytes) -> Markdown:
    """Google's CSV export of a Sheets file: comma-separated, always."""
    return _table(decoded(data), ",")


def _table(text: str, delimiter: str) -> Markdown:
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    rows: list[list[str]] = []
    broken = False
    try:
        for row in reader:
            rows.append(row)
            if len(rows) > MAX_ROWS + 1:
                break
    except csv.Error:
        broken = True
    found = written(rows, max_rows=MAX_ROWS)
    return Markdown(found.text, found.truncated or broken)


def written(rows: list[list[str]], *, max_rows: int, max_cell: int = MAX_CELL_CHARS) -> Markdown:
    """`rows` of plain cells as one table, the first its head, at most `max_rows` below
    it; empty rows are left out."""
    truncated = len(rows) > max_rows + 1
    kept: list[list[str]] = []
    for row in rows[: max_rows + 1]:
        cells = [_cell(v, max_cell) for v in row[:MAX_COLUMNS]]
        truncated = truncated or len(row) > MAX_COLUMNS or any(lost for _, lost in cells)
        if any(cell for cell, _ in cells):
            kept.append([cell for cell, _ in cells])
    if not kept:
        return Markdown("", truncated)
    width = max(len(r) for r in kept)
    lines = [_row(kept[0], width), "|" + " --- |" * width]
    lines += [_row(r, width) for r in kept[1:]]
    table = cut("\n".join(lines))
    return Markdown(table.text, truncated or table.truncated)
