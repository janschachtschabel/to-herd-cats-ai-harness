"""A spreadsheet as a page's table (plan M11 decision 10, task 6; moved from `drive` by
plan M5 rest, decision 1), pure: a CSV file or Google's CSV export of a Sheets file
(its first sheet) as one Markdown table, the first row its
head, at most `MAX_ROWS` (500) rows below it and `MAX_COLUMNS` (50) columns; each cell
cleaned and escaped (`html_writer.markdown_text`: `|` too), a line break in a cell a
space. More rows or columns, a field beyond the reader's size or text the CSV reader
refuses end the table there: `truncated`."""

import csv
import io

from app.core.html_writer import markdown_text
from app.modules.conversion.texts import Markdown, cut, decoded

MAX_ROWS = 500
MAX_COLUMNS = 50
MAX_CELL_CHARS = 1000


def _cell(value: str) -> str:
    flat = " ".join(value[: MAX_CELL_CHARS + 1].split())
    return markdown_text(flat[:MAX_CELL_CHARS])


def _row(cells: list[str], width: int) -> str:
    return "| " + " | ".join(cells + [""] * (width - len(cells))) + " |"


def from_csv(data: bytes) -> Markdown:
    reader = csv.reader(io.StringIO(decoded(data), newline=""))
    rows: list[list[str]] = []
    truncated = False
    try:
        for row in reader:
            if len(rows) > MAX_ROWS:
                truncated = True
                break
            if len(row) > MAX_COLUMNS:
                truncated = True
            rows.append([_cell(v) for v in row[:MAX_COLUMNS]])
    except csv.Error:
        truncated = True
    rows = [r for r in rows if any(r)] if rows else rows
    if not rows:
        return Markdown("", truncated)
    width = max(1, *(len(r) for r in rows))
    lines = [_row(rows[0], width), "|" + " --- |" * width]
    lines += [_row(r, width) for r in rows[1:]]
    table = cut("\n".join(lines))
    return Markdown(table.text, truncated or table.truncated)
