"""A table's words that Docling's table model gave no cell (review M5 MB5-1), on stand-ins
for Docling's own classes: `conversion/table_words.py` is pure. The real classes are
`test_conversion_docling.py`'s matter, the real model `scripts/convert_check.py`'s."""

from types import SimpleNamespace as Fake
from typing import Any

import pytest

from app.modules.conversion import table_words
from app.modules.conversion.table_words import TooManyPairs, keep

HEAD = ("Raum", "Fläche", "Höhe")
KITCHEN = ("Küche", "14,5", "2,60")
OFFICE = ("Büro", "22,0", "2,75")
HALL = ("Flur", "8,3", "2,55")
STEP = 24.0


def box(left: float, top: float, right: float, bottom: float) -> Any:
    return Fake(l=left, t=top, r=right, b=bottom)


def at(line: float, column: float, text: str = "wort") -> Any:
    left, top = 66 + 150 * column, 310 + STEP * line
    return box(left, top, left + 6 * len(text), top + 11)


def word(text: str, line: float, column: float) -> Any:
    rect = at(line, column, text)
    return Fake(text=text, rect=Fake(to_bounding_box=lambda: rect))


def cell(row: int, column: int, text: str = "", bbox: Any = None, **spans: int) -> Any:
    rows, columns = spans.get("rows", 1), spans.get("columns", 1)
    return Fake(
        text=text,
        bbox=bbox,
        start_row_offset_idx=row,
        end_row_offset_idx=row + rows,
        start_col_offset_idx=column,
        end_col_offset_idx=column + columns,
        row_span=rows,
        col_span=columns,
        column_header=row == 0,
        row_header=column == 0,
        row_section=False,
    )


class Data:
    """`TableData`: its own list of the table's very cells, a grid made of them."""

    def __init__(self, cells: list[Any], num_rows: int, num_cols: int) -> None:
        self.table_cells, self.num_rows, self.num_cols = list(cells), num_rows, num_cols

    def rows(self) -> list[tuple[str, ...]]:
        grid = [[""] * self.num_cols for _ in range(self.num_rows)]
        for c in self.table_cells:
            for row in range(c.start_row_offset_idx, c.end_row_offset_idx):
                for column in range(c.start_col_offset_idx, c.end_col_offset_idx):
                    grid[row][column] = c.text
        return [tuple(line) for line in grid]


def table(
    words: list[Any], cells: list[Any], num_rows: int, num_cols: int = 3, children: Any = ()
) -> tuple[Any, Data]:
    cluster = Fake(cells=words, children=list(children))
    made = Fake(cluster=cluster, table_cells=cells, num_rows=num_rows, num_cols=num_cols)
    return made, Data(cells, num_rows, num_cols)


def printed(*lines: tuple[str, ...]) -> list[Any]:
    """The words of the page, a line each."""
    return [word(t, r, c) for r, line in enumerate(lines) for c, t in enumerate(line) if t]


def seen(*lines: tuple[int, tuple[str, ...]]) -> list[Any]:
    """The model's cells: for each of its rows, the line of the page it lies on."""
    return [
        cell(r, c, text, at(line, c, text) if text else None)
        for r, (line, texts) in enumerate(lines)
        for c, text in enumerate(texts)
    ]


def test_a_lost_word_goes_into_its_empty_cell() -> None:
    lines = (HEAD, KITCHEN, OFFICE, HALL)
    cells = seen((0, HEAD), (1, KITCHEN), (2, ("Büro", "22,0", "")), (3, HALL))
    made, data = table(printed(*lines), cells, 4)
    assert keep(made, data) == []
    assert data.rows() == list(lines)


def test_a_place_the_model_named_no_cell_for_gets_one() -> None:
    lines = (HEAD, KITCHEN, OFFICE, HALL)
    cells = seen((0, HEAD), (1, KITCHEN), (2, OFFICE), (3, HALL))
    del cells[8]
    made, data = table(printed(*lines), cells, 4)
    assert keep(made, data) == []
    assert data.rows() == list(lines)


def test_several_words_of_one_cell_are_joined_as_they_are_read() -> None:
    cells = seen((0, HEAD), (1, ("Küche", "14,5", "")))
    words = [*printed(HEAD, ("Küche", "14,5", "")), word("Meter", 1, 2.2), word("2,60", 1, 2)]
    made, data = table(words, cells, 2)
    data_columns = word("Höhe des ganzen Raums", 0, 2)  # a header as wide as both words
    words[2] = data_columns
    cells[2].text, cells[2].bbox = data_columns.text, data_columns.rect.to_bounding_box()
    assert keep(made, data) == []
    assert data.rows()[1] == ("Küche", "14,5", "2,60 Meter")


def test_a_row_the_model_left_out_becomes_a_row_of_its_own() -> None:
    """What the real model makes of `bericht.pdf`."""
    lines = (HEAD, KITCHEN, OFFICE, HALL)
    made, data = table(printed(*lines), seen((0, HEAD), (1, KITCHEN), (3, HALL)), 3)
    assert keep(made, data) == []
    assert (data.num_rows, data.rows()) == (4, list(lines))
    added = [c for c in data.table_cells if c.text in OFFICE]
    assert [(c.column_header, c.row_header, c.bbox) for c in added] == [(False, False, None)] * 3


def test_several_rows_left_out_come_back_in_their_order() -> None:
    lines = (HEAD, KITCHEN, OFFICE, ("Bad", "6,1", ""), HALL, ("Keller", "30,0", "2,10"))
    cells = seen((0, HEAD), (4, HALL), (5, lines[5]))
    made, data = table(printed(*lines), cells, 3)
    assert keep(made, data) == []
    assert data.rows() == list(lines)


def test_rows_the_model_left_empty_are_filled_before_one_is_added() -> None:
    lines = (HEAD, KITCHEN, OFFICE, HALL)
    none = ("", "", "")
    made, data = table(printed(*lines), seen((0, HEAD), (1, none), (3, HALL)), 3)
    assert keep(made, data) == []
    assert data.rows() == list(lines)


def test_the_header_and_the_last_row_are_no_place_between_two() -> None:
    lines = (HEAD, KITCHEN, OFFICE, HALL)
    made, data = table(printed(*lines), seen((1, KITCHEN), (2, OFFICE)), 2)
    assert keep(made, data) == ["Raum Fläche Höhe", "Flur 8,3 2,55"]
    assert data.rows() == [KITCHEN, OFFICE]


def test_no_row_is_added_inside_a_cell_that_spans_it() -> None:
    lines = (HEAD, KITCHEN, OFFICE, HALL)
    cells = seen((0, HEAD), (1, KITCHEN), (3, HALL))
    cells[3] = cell(1, 0, "Küche", at(1, 0, "Küche"), rows=2)
    del cells[6]
    made, data = table(printed(*lines), cells, 3)
    assert keep(made, data) == ["Büro 22,0 2,75", "Flur"]
    assert data.num_rows == 3


def test_nothing_docling_wrote_is_overwritten() -> None:
    words = [*printed(HEAD, KITCHEN), word("(netto)", 1, 1.3)]
    cells = seen((0, HEAD), (1, KITCHEN))
    wide = word("Fläche in Quadratmetern", 0, 1)
    words[1], cells[1].text, cells[1].bbox = wide, wide.text, wide.rect.to_bounding_box()
    made, data = table(words, cells, 2)
    assert keep(made, data) == ["(netto)"]
    assert data.rows()[1] == KITCHEN


def test_a_word_across_two_columns_goes_behind_the_table() -> None:
    lines = (HEAD, KITCHEN, HALL)
    across = "nicht gemessen, siehe Anlage"
    words = [*printed(HEAD, ("Küche", "", ""), HALL), word(across, 1, 1)]
    made, data = table(words, seen((0, HEAD), (1, ("Küche", "", "")), (2, HALL)), 3)
    assert keep(made, data) == [across]
    assert data.rows() == [HEAD, ("Küche", "", ""), lines[2]]


def test_a_line_with_one_word_across_two_columns_goes_behind_as_a_whole() -> None:
    words = [
        *printed(HEAD, (), HALL),
        word("Büro", 1, 0),
        word("nicht gemessen, siehe Anlage", 1, 1),
    ]
    made, data = table(words, seen((0, HEAD), (2, HALL)), 2)
    assert keep(made, data) == ["Büro nicht gemessen, siehe Anlage"]
    assert data.rows() == [HEAD, HALL]


def test_cells_that_span_say_nothing_of_a_row_or_column() -> None:
    title = "Räume im Erdgeschoss des Hauses, die der Prüfer sah, mit Maßen"
    lines = (HEAD, KITCHEN, OFFICE)
    cells = [cell(0, 0, title, at(-1, 0, title), columns=3)]
    cells += [
        cell(r + 1, c, t, at(r, c, t))
        for r, line in enumerate(lines[:2])
        for c, t in enumerate(line)
    ]
    cells += [cell(3, 0, "Büro", at(2, 0, "Büro")), cell(3, 1, "22,0", at(2, 1, "22,0"))]
    cells += [cell(3, 2, "", at(9, 2))]
    made, data = table([word(title, -1, 0), *printed(*lines)], cells, 4)
    assert keep(made, data) == []
    assert data.rows() == [(title,) * 3, *lines]


def test_words_docling_took_from_the_file_itself_are_not_said_twice() -> None:
    """A text cell across a whole line matches no box enough: Docling reads each box's
    words from the file (`get_text_in_rect`)."""
    line = word("Küche 14,5 2,60", 1, 0)
    line.rect = Fake(to_bounding_box=lambda: box(66, 334, 390, 345))
    made, data = table([*printed(HEAD), line], seen((0, HEAD), (1, KITCHEN)), 2)
    assert keep(made, data) == []
    assert data.rows() == [HEAD, KITCHEN]


def test_the_same_word_in_the_row_above_does_not_hide_a_lost_one() -> None:
    lines = (HEAD, ("Küche", "ja", "ja"), ("Büro", "ja", "ja"))
    cells = seen((0, HEAD), (1, lines[1]), (2, ("Büro", "ja", "")))
    cells[5].bbox = box(360, 330, 380, 360)  # reaches a little into the line below
    made, data = table(printed(*lines), cells, 3)
    assert keep(made, data) == []
    assert data.rows() == list(lines)


def test_a_cell_that_holds_more_than_text_is_not_empty() -> None:
    """Docling's `RichTableCell` (a picture, a form's field) names what it holds."""
    cells = seen((0, HEAD), (1, ("Küche", "14,5", "")))
    cells[5].ref = object()
    made, data = table(printed(HEAD, KITCHEN), cells, 2)
    assert keep(made, data) == ["2,60"]


class Document:
    def __init__(self, *tables: Any) -> None:
        self.tables = list(tables)
        self.after: list[tuple[Any, str]] = []

    def insert_text(self, *, sibling: Any, label: str, text: str, prov: Any, after: bool) -> None:
        assert label == "text" and after and prov == sibling.prov[0]
        self.after.append((sibling, text))


def result(made: Any, item: Any) -> Any:
    text = Fake(cluster=made.cluster, text="kein Tabellenteil")
    return Fake(assembled=Fake(elements=[text, made]), document=Document(item))


def test_what_has_no_place_becomes_a_paragraph_behind_its_table() -> None:
    made, data = table(printed(HEAD, KITCHEN, OFFICE, HALL), seen((1, KITCHEN), (2, OFFICE)), 2)
    item = Fake(data=data, prov=["page 1"])
    converted = result(made, item)
    assert table_words.keep_all(converted) is True
    assert converted.document.after == [(item, "Raum Fläche Höhe Flur 8,3 2,55")]


def test_a_file_without_tables_is_whole() -> None:
    assert table_words.keep_all(Fake(assembled=Fake(elements=[]), document=Document())) is True


@pytest.mark.parametrize(("children", "whole"), [([object()], True), ([], False)])
def test_a_table_without_a_grid_is_whole_where_docling_kept_its_text(
    children: list[Any], whole: bool
) -> None:
    made, data = table(printed(HEAD, KITCHEN), [], 0, 0, children=children)
    converted = result(made, Fake(data=data))
    assert table_words.keep_all(converted) is whole
    assert converted.document.after == []


def test_beyond_the_bound_the_table_stays_and_is_not_whole(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(table_words, "MAX_PAIRS", 8)
    lines = (HEAD, KITCHEN, HALL)
    made, data = table(printed(*lines), seen((0, HEAD), (1, ("Küche", "14,5", "")), (2, HALL)), 3)
    with pytest.raises(TooManyPairs):
        keep(made, data)
    assert table_words.keep_all(result(made, Fake(data=data))) is False
    assert data.rows()[1] == ("Küche", "14,5", "")


@pytest.mark.parametrize("missing", ["rect", "text"])
def test_a_docling_that_renamed_something_costs_no_more_than_the_mark(missing: str) -> None:
    lines = (HEAD, KITCHEN)
    made, data = table(printed(*lines), seen((0, HEAD), (1, ("Küche", "14,5", ""))), 2)
    delattr(made.cluster.cells[0], missing)
    assert table_words.keep_all(result(made, Fake(data=data))) is False
    assert data.rows() == [HEAD, ("Küche", "14,5", "")]


def test_lost_words_of_a_table_the_document_does_not_show_are_not_kept_silent() -> None:
    """A Docling that copies the cells: ours would be filled, the document's not."""
    lines = (HEAD, KITCHEN)
    made, data = table(printed(*lines), seen((0, HEAD), (1, ("Küche", "14,5", ""))), 2)
    other = Data(seen((0, HEAD), (1, ("Küche", "14,5", ""))), 2, 3)
    assert table_words.keep_all(result(made, Fake(data=other))) is False
    assert keep(made, data) == []
