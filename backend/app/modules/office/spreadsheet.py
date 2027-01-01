"""A spreadsheet as an .xlsx file (spec 2027-01-01), pure: the header fixed and
filterable, each column in its format and as wide as what it holds, formulas with their
results beside them, every sheet printed on A4 one page wide."""

from io import BytesIO

from xlsxwriter import Workbook
from xlsxwriter.format import Format
from xlsxwriter.worksheet import Worksheet

from app.modules.office.formulas import Result
from app.modules.office.sheets import Laid, Sheet, lay_out

FONT = {"font_name": "Arial", "font_size": 10, "valign": "top"}
HEADER = {"bold": True, "bg_color": "#E7ECF3", "bottom": 1, "text_wrap": True}
TOTAL = {"bold": True, "top": 1}
# 14 and 22 are Excel's own formats: shown as the reader's computer writes dates.
_CODES: dict[str, str | int] = {
    "text": "General",
    "plain": "General",
    "whole": "0",  # as General shows 12 digits and more as 1.5E+11
    "number": "#,##0.00",
    "integer": "#,##0",
    "eur": '#,##0.00 "€"',
    "usd": '"$"#,##0.00',
    "gbp": '"£"#,##0.00',
    "chf": '"CHF" #,##0.00',
    "percent": "0.0%",
    "date": 14,
    "datetime": 22,
}
_WIDTHS = {"date": 12, "datetime": 18}
NARROWEST, WIDEST = 9, 60
LANDSCAPE_FROM = 7  # columns


def xlsx(title: str, sheets: list[Sheet]) -> bytes:
    """The file; `SheetProblem` or `CellProblem` for what cannot stand in one."""
    laid, results = lay_out(sheets)
    file = BytesIO()
    book = Workbook(
        file,
        {
            "in_memory": True,
            "strings_to_formulas": False,
            "strings_to_numbers": False,
            "strings_to_urls": False,
        },
    )
    book.set_properties({"title": title[:255], "author": "To Herd Cats"})
    styles = _Styles(book)
    for one in laid:
        _write(book.add_worksheet(one.sheet.name), one, results, styles)
    book.close()
    return file.getvalue()


class _Styles:
    def __init__(self, book: Workbook) -> None:
        self.book = book
        self.made: dict[tuple[str, bool, bool], Format] = {}
        self.header = book.add_format(FONT | HEADER)
        self.header_right = book.add_format(FONT | HEADER | {"align": "right"})

    def of(self, shape: str, *, total: bool, wrap: bool) -> Format:
        key = (shape, total, wrap)
        if key not in self.made:
            look = FONT | {"num_format": _CODES[shape]} | (TOTAL if total else {})
            self.made[key] = self.book.add_format(look | ({"text_wrap": True} if wrap else {}))
        return self.made[key]


def _write(
    page: Worksheet, laid: Laid, results: dict[tuple[str, int, int], Result], styles: _Styles
) -> None:
    grid = laid.grid
    key = grid.name.casefold()
    for at, column in enumerate(laid.sheet.columns, start=1):
        header = styles.header if column.format in ("text", "plain") else styles.header_right
        page.write_string(0, at - 1, str(grid.values[1, at]), header)
        widest = _length(str(grid.values[1, at]), column.format) + 2  # the filter's arrow
        for row in range(2, grid.rows + 1):
            result = results.get((key, row, at))
            value = result.value if result else grid.values.get((row, at))
            long = isinstance(value, str) and (len(value) > WIDEST or "\n" in value)
            shape = "whole" if _is_long(value, column.format) else column.format
            style = styles.of(shape, total=row == laid.total_row, wrap=long)
            if value is not None:
                widest = max(widest, _length(value, column.format))
            if result:
                page.write_formula(row - 1, at - 1, result.text, style, _shown(result.value))
            elif isinstance(value, bool):
                page.write_boolean(row - 1, at - 1, value, style)
            elif isinstance(value, str):
                page.write_string(row - 1, at - 1, value, style)
            elif value is not None:
                page.write_number(row - 1, at - 1, value, style)
            elif row == laid.total_row:
                page.write_blank(row - 1, at - 1, None, style)
        page.set_column(at - 1, at - 1, min(max(widest + 1, NARROWEST), WIDEST))
    page.freeze_panes(1, 0)
    if laid.sheet.rows:
        page.autofilter(0, 0, len(laid.sheet.rows), grid.columns - 1)
    page.repeat_rows(0)
    page.set_paper(9)  # A4
    page.fit_to_pages(1, 0)
    if grid.columns >= LANDSCAPE_FROM:
        page.set_landscape()


def _is_long(value: str | float | bool | None, shape: str) -> bool:
    whole = isinstance(value, float) and value.is_integer() and 1e11 <= abs(value) < 1e15
    return whole and shape in ("text", "plain")


def _shown(value: str | float | bool) -> str | float | bool:
    """A whole number without its ".0", which some readers would show."""
    whole = isinstance(value, float) and value.is_integer() and abs(value) < 1e15
    return int(value) if whole else value


def _length(value: str | float | bool, shape: str) -> int:
    """Characters a cell takes as it is shown, near enough for a column's width."""
    if isinstance(value, str):
        return max(map(len, value.split("\n")))
    if isinstance(value, bool) or shape in _WIDTHS:
        return _WIDTHS.get(shape, 8)
    if shape in ("text", "plain"):
        return len(format(value, ".0f" if _is_long(value, shape) else ".10g"))
    if shape == "percent":
        return len(f"{value:.1%}")
    return len(f"{value:,.2f}") + (4 if shape in ("eur", "usd", "gbp", "chf") else 0)
