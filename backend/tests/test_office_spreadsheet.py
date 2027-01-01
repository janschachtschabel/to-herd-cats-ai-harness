"""Excel files as a reader finds them (spec 2027-01-01): read back with the app's own
reader, and looked at in the parts that say how they look."""

import zipfile
from io import BytesIO

import pytest

from app.modules.conversion.xlsx_text import from_xlsx
from app.modules.office.formulas import CellProblem
from app.modules.office.sheets import CellIn, Column, Sheet, SheetProblem
from app.modules.office.spreadsheet import xlsx


def _read(*sheets: Sheet) -> str:
    return from_xlsx(BytesIO(xlsx("Zahlen", list(sheets)))).text


def _part(name: str, *sheets: Sheet) -> str:
    with zipfile.ZipFile(BytesIO(xlsx("Zahlen", list(sheets)))) as book:
        return book.read(name).decode()


COSTS = Sheet(
    "Kosten",
    [
        Column("Posten"),
        Column("Datum", "date"),
        Column("Netto", "eur", total=True),
        Column("Satz", "percent"),
        Column("Brutto", "eur", total=True),
    ],
    [
        ["Miete", "2027-01-31", 1000, 0.19, "=C2*(1+D2)"],
        ["Strom", "2027-02-28", "250.5", 0.19, "=C3*(1+D3)"],
        ["Offen", None, None, None, None],
    ],
    total_label="Summe",
)


def test_values_formulas_and_totals_are_read_back() -> None:
    text = _read(COSTS, Sheet("Übersicht", [Column("Brutto", "eur")], [["=Kosten!E5"]]))
    assert "| Miete | 2027-01-31 | 1000 | 19 % | 1190 |" in text
    assert "| Strom | 2027-02-28 | 250.5 | 19 % | 298.095 |" in text
    assert "| Summe |  | 1250.5 |  | 1488.095 |" in text
    assert text.rstrip().endswith("| 1488.095 |")


def test_formulas_stand_in_the_file_with_their_result() -> None:
    sheet = _part("xl/worksheets/sheet1.xml", COSTS)
    assert "<f>SUM(C2:C4)</f><v>1250.5</v>" in sheet
    assert 'state="frozen"' in sheet
    assert '<autoFilter ref="A1:E4"/>' in sheet
    assert 'paperSize="9"' in sheet


def test_text_is_never_a_formula_or_a_link() -> None:
    rows: list[list[str | float | bool | None]] = [
        ["'=A1"],
        ["https://example.com"],
        ["007"],
        [True],
    ]
    sheet = _part("xl/worksheets/sheet1.xml", Sheet("S", [Column("T")], rows))
    assert "<f>" not in sheet
    assert "hyperlink" not in sheet
    assert "| =A1 |" in _read(Sheet("S", [Column("T")], rows))
    assert "| 007 |" in _read(Sheet("S", [Column("T")], rows))


@pytest.mark.parametrize(
    ("column", "cell", "why"),
    [
        (Column("N", "number"), "1.234,56", "not a number"),
        (Column("N", "integer"), float("nan"), "not a number"),
        (Column("D", "date"), "31.01.2027", "2027-01-31"),
        (Column("D", "date"), "2027-02-30", "no date"),
        (Column("D", "date"), 46000, "written as text"),
        (Column("D", "date"), "1899-01-01", "before 1900"),
        (Column("D", "datetime"), "2027-01-31T10:00+01:00", "no datetime"),
        (Column("T"), "x" * 32_768, "at most"),
        (Column("T"), "=B9", "outside"),
    ],
)
def test_a_cell_that_cannot_be_written_is_named(
    column: Column, cell: str | float | bool | None, why: str
) -> None:
    with pytest.raises(CellProblem, match=why) as refused:
        xlsx("x", [Sheet("S", [column], [[cell]])])
    assert str(refused.value).startswith("S!A2: ")


@pytest.mark.parametrize(
    "sheets",
    [
        [],
        [Sheet("a/b", [Column("x")], [])],
        [Sheet("x" * 32, [Column("x")], [])],
        [Sheet("A", [Column("x")], []), Sheet("a", [Column("x")], [])],
        [Sheet("History", [Column("x")], [])],
        [Sheet("A", [], [])],
        [Sheet("A", [Column("x")], [["a", "b"]])],
        [Sheet("A", [Column("x", "text", total=True)], [["a"]])],
        [Sheet("A", [Column("x")] * 51, [])],
        [Sheet("A", [Column("x")], [["a"]] * 5_001)],
        [Sheet(f"S{i}", [Column("x")] * 50, [["a"]] * 1_000) for i in range(2)],
    ],
)
def test_a_table_that_cannot_be_made_is_refused(sheets: list[Sheet]) -> None:
    with pytest.raises(SheetProblem):
        xlsx("x", sheets)


def test_a_sheet_without_rows_has_its_header() -> None:
    assert "| Name |" in _read(Sheet("Leer", [Column("Name"), Column("B", "eur", total=True)], []))


def test_the_largest_workbook() -> None:
    rows: list[list[str | float | bool | None]] = [
        [1, 2, 3, 4, "=SUM(A2:D2)"] * 2 for _ in range(5_000)
    ]
    file = xlsx("x", [Sheet("S", [Column(f"c{i}", "number", total=True) for i in range(10)], rows)])
    assert len(file) < 5_000_000


def test_long_whole_numbers_keep_every_digit() -> None:
    """Review of 1 Jan 2027, findings 4 and 7."""
    sheet = Sheet("S", [Column("Nr.")], [[1234567890123456789], [4006381333931], [42]])
    read = _read(sheet)
    assert all(number in read for number in ("1234567890123456789", "4006381333931", "42"))
    for shape, number in (("number", 10**15), ("text", 10**400), ("number", -(10**400))):
        with pytest.raises(CellProblem):
            xlsx("t", [Sheet("S", [Column("Nr.", shape)], [[number]])])


def test_signs_xml_has_no_place_for() -> None:
    with pytest.raises(SheetProblem):
        xlsx("t", [Sheet("a\uffff", [Column("A")], [])])
    assert "ab" in _part("xl/sharedStrings.xml", Sheet("S", [Column("A")], [["a\uffff\x01b"]]))


def test_large_whole_numbers_are_still_added_up() -> None:
    """Second review of 1 Jan 2027, N1: as texts they fell out of every total."""
    rows: list[list[CellIn]] = [[150000000000], [250000000000], [5], ["=SUM(A2:A4)"]]
    sheet = Sheet("S", [Column("A")], rows)
    assert "400000000005" in _read(sheet)
    assert 'formatCode="0"' in _part("xl/styles.xml", sheet) or 'numFmtId="1"' in _part(
        "xl/styles.xml", sheet
    )
