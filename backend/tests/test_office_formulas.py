"""Formulas of a workbook: read, worked out, and refused in words (spec 2027-01-01)."""

from collections.abc import Sequence

import pytest

from app.modules.office.days import read
from app.modules.office.formula_text import FormulaProblem, parse
from app.modules.office.formulas import MAX_WORK, CellProblem, Grid, work_out


def _value(formula: str, *columns: Sequence[object]) -> object:
    """`formula` beside a table whose columns are given, rows from 2."""
    rows = max((len(column) for column in columns), default=0) + 1
    grid = Grid("Daten", rows, len(columns) + 1)
    for at, column in enumerate(columns, start=1):
        for row, value in enumerate(column, start=2):
            grid.values[row, at] = value  # type: ignore[assignment]
    other = Grid("Blatt 2", 1, 1, {}, {(1, 1): formula})
    return work_out([grid, other])["blatt 2", 1, 1].value


NUMBERS = [1.5, 2.5, None, "x", True, 6]


@pytest.mark.parametrize(
    ("formula", "value"),
    [
        ("=1+2*3", 7),
        ("=(1+2)*3", 9),
        ("=2^3^2", 64),  # from the left, as Excel
        ("=-2^2", 4),  # its minus binds tighter
        ("=10-2-3", 5),
        ("=50%*8", 4),
        ('="a"&1.50&TRUE', "a1.5TRUE"),
        ('="Ab"="aB"', True),
        ("=1<>2", True),
        ('=5<"a"', True),
        ("=SUM(Daten!A2:A7)", 10),
        ("=sum('Daten'!$A$2:$A$7, 5)", 15),
        ("=AVERAGE(Daten!A2:A7)", 10 / 3),
        ("=MEDIAN(Daten!A2:A7)", 2.5),
        ("=MIN(Daten!A2:A7)+MAX(Daten!A2:A7)", 7.5),
        ("=COUNT(Daten!A2:A7)", 3),
        ("=COUNTA(Daten!A2:A7)", 5),
        ("=ROUND(1.005,2)", 1.01),
        ("=ROUND(-2.5,0)", -3),
        ("=ROUND(1234,-2)", 1200),
        ("=ROUNDUP(1.01,1)", 1.1),
        ("=ROUNDDOWN(1.99,1)", 1.9),
        ("=ABS(-3)", 3),
        ('=IF(Daten!A2>1,"ja","nein")', "ja"),
        ("=IF(0,1)", False),
        ("=IF(Daten!A4=0,0,1/Daten!A4)", 0),  # the branch not taken is not worked out
        ("=AND(1,Daten!A2:A7)", True),
        ("=OR(FALSE,NOT(TRUE))", False),
        ('=SUMIF(Daten!A2:A7,">2")', 8.5),
        ('=COUNTIF(Daten!A2:A7,"x")', 1),
        ('=COUNTIF(Daten!A2:A7,"<>x")', 5),
        ("=COUNTIF(Daten!A2:A7,6)", 1),
        ("=Daten!A4", 0),
    ],
)
def test_what_a_formula_comes_to(formula: str, value: object) -> None:
    found = _value(formula, NUMBERS)
    assert found == pytest.approx(value) if isinstance(value, float) else found == value


def test_a_sum_by_a_second_column() -> None:
    assert _value('=SUMIF(Daten!A2:A4,"Nord",Daten!B2:B4)', ["Nord", "Süd", "nord"], [1, 2, 4]) == 5
    assert (
        _value('=AVERAGEIF(Daten!A2:A4,"nord",Daten!B2:B4)', ["Nord", "Süd", "nord"], [1, 2, 4])
        == 2.5
    )


@pytest.mark.parametrize(
    ("formula", "why"),
    [
        ('=WEBSERVICE("https://x")', "not known here"),
        ('=HYPERLINK("https://x","y")', "not known here"),
        ("=cmd|'/c calc'!A1", "cannot be read"),
        ("=[Buch.xlsx]Tabelle!A1", "other files"),
        ("='[Buch.xlsx]Tabelle'!A1", "no sheet named"),
        ("=SUMME(A1:A2)", "not known here"),
        ("=SUM(1;2)", "commas"),
        ("=1,5*2", "a point"),
        ("=SUM(Daten!A:A)", "names its rows"),
        ("=1/0", "divides by zero"),
        ('="a"+1', "the text"),
        ("=Daten!A99", "outside the table"),
        ("=Daten!A2:A4", "a range stands"),
        ("=SUM(1", "parenthesis"),
        ("=", "too early"),
        ("=ROUND(1)", "number of arguments"),
        ("=A1", "itself"),
        ("=9^999", "too large"),
        ("=(0-1)^0.5", "no result"),
        ("=AVERAGE(Daten!A5)", "no number"),
        ("=" + "(" * 60 + "1" + ")" * 60, "nested"),
        ("=1" + "+1" * 200, "operations"),
        ("=" + "1" * 2000, "longer than"),
        ('=COUNTIF(Daten!A2:A7,"N*")', "patterns"),
    ],
)
def test_what_is_refused_names_its_cell_and_why(formula: str, why: str) -> None:
    with pytest.raises(CellProblem, match=why) as refused:
        _value(formula, NUMBERS)
    assert str(refused.value).startswith("Blatt 2!A1: ")


def test_a_sheets_name_is_written_in_quotes() -> None:
    # Without them Excel takes Q1 for a cell and calls the file damaged.
    assert (
        parse("=sum(Q1!b2:b3)+Preisübersicht!$A$1").text == "=SUM('Q1'!B2:B3)+'Preisübersicht'!$A$1"
    )
    assert parse("='Anna''s'!A1").text == "='Anna''s'!A1"


def test_a_long_running_total_is_worked_out() -> None:
    grid = Grid("S", 5_001, 2, {(row, 1): 1.0 for row in range(2, 5_002)})
    grid.formulas = {(row, 2): f"=B{row - 1}+A{row}" for row in range(5_001, 2, -1)}
    grid.formulas[2, 2] = "=A2"
    assert work_out([grid])["s", 5_001, 2].value == 5_000


def test_formulas_that_rest_on_each_other_are_refused() -> None:
    with pytest.raises(CellProblem, match="circular"):
        work_out([Grid("S", 2, 2, {}, {(2, 1): "=B2", (2, 2): "=SUM(A2:A2)"})])


def test_the_cells_read_are_counted() -> None:
    grid = Grid("S", 5_001, 3, {(row, 1): 1.0 for row in range(2, 5_002)})
    grid.formulas = {(row, 2): f"=SUM(A$2:A{row})" for row in range(2, 5_002)}
    with pytest.raises(CellProblem, match="too many cells"):
        work_out([grid])
    assert MAX_WORK < 5_000**2 / 2


@pytest.mark.parametrize(
    "formula", ['="' + '"' * 996, "='" + "'" * 997, "=" + "$" * 900, "=" + "A" * 990]
)
def test_odd_text_is_refused_at_once(formula: str) -> None:
    with pytest.raises(FormulaProblem):
        parse(formula)


@pytest.mark.parametrize(
    ("formula", "value"),
    [
        ("=0.1+0.2=0.3", True),
        ("=1-0.9=0.1", True),
        ("=(0.1+0.2)-0.3", 0),
        ("=ROUNDUP(0.1+0.2,1)", 0.3),
        ("=ROUNDUP(1.1*3,1)", 3.3),
        ("=ROUNDDOWN(4.35*100,0)", 435),
        ('=SUMIF(Daten!A2:A5,"4711",Daten!B2:B5)', 15),
        ("=SUMIF(Daten!A2:A5,4711,Daten!B2:B5)", 15),
        ("=SUMIF(Daten!A2:A5,Daten!A2,Daten!B2:B5)", 15),
        ('=SUMIF(Daten!A2:A5,"<>4711",Daten!B2:B5)', 60),
        ('=COUNTIF(Daten!B2:B5,">=10")', 3),
        ('=COUNTIF(Daten!A2:A5,">1")', 0),  # texts are neither larger nor smaller
        ('=COUNTIF(Daten!A2:A5,"AB")', 1),
        ('=COUNTIF(Daten!B2:B5,"1e1")', 1),
        ('=COUNTIF(Daten!B2:B5," 1000% ")', 1),
        ('=COUNTIF(Daten!B2:B5,"1E999")', 0),
        ('="ä"<"b"', True),
        ('="ä"="a"', False),
        ('=COUNTIF(Daten!A2:A5,">AA")', 1),
        ("=999999999999999-999999999999998", 1),
        ('=-0&""', "0"),
        ('=COUNTIF(Daten!C2:C5,">2027-01-01")', 2),
        ('=COUNTIF(Daten!C2:C5,"2027-01-31")', 1),
        ('=SUMIF(Daten!C2:C5,">=2027-01-31T00:00",Daten!B2:B5)', 15),
        ('=COUNTIF(Daten!D2:D5,"<P")', 2),
        ('=COUNTIF(Daten!D2:D5,">P")', 1),
        ('="a\r\nb"', "a\nb"),
    ],
)
def test_numbers_as_a_spreadsheet_sees_them(formula: str, value: object) -> None:
    """Review of 1 Jan 2027, findings 5 and 6; the values are LibreOffice's."""
    days = [read(day) for day in ("2027-01-31", "2026-01-31", "2027-03-01")]
    names = ["Özil", "Maier", "Zorn"]
    numbers = [10.0, 20.0, 5.0, 40.0]
    assert _value(formula, ["4711", "4712", "4711", "ab"], numbers, days, names) == value


@pytest.mark.parametrize(
    "formula",
    [
        "=1E999",
        "=SUM(1E999,-1E999)",
        "=1E300*1E300",
        "=1/(1E300*1E300)",
        "=10^400",
        "=MEDIAN(1.7E308,1.7E308)",
        '="a\x01b"',
        '="a\uffff"',
        '="\ud800"',
        '="' + "x" * 256 + '"',
        "=SUM(" + ",".join("1" for _ in range(256)) + ")",
    ],
)
def test_what_no_spreadsheet_holds_is_refused_in_words(formula: str) -> None:
    """Findings 3, 4 and 9: never another error, which would end the run."""
    with pytest.raises(CellProblem):
        _value(formula)


def _doubled(others: list[str]) -> Grid:
    """A short text doubled to 30,720 characters in row 11, then `others`."""
    formulas = {(row, 1): f"=A{row - 1}&A{row - 1}" for row in range(2, 12)}
    formulas |= {(row, 1): formula for row, formula in enumerate(others, start=12)}
    return Grid("S", len(others) + 11, 1, {(1, 1): "ü" * 30}, formulas)


def test_long_texts_are_counted_however_short_their_formulas() -> None:
    """Findings 1 and 2: a few thousand characters filled the memory or kept a processor
    busy for minutes."""
    with pytest.raises(CellProblem, match="too long together"):
        work_out([_doubled(["=A$11"] * 100)])
    lone = ["=COUNTIF(A$11:A$70,A$11)"] * 200
    with pytest.raises(CellProblem, match="read too many cells"):
        work_out([_doubled(["=A$11"] * 50 + ["=1"] * 9 + lone)])
