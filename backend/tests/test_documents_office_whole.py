"""Nothing of an Office file is lost without a word (review of spec 2026-12-30): lists with
their numbers, notes, drawings, and every cut said by `truncated`."""

import io

import pytest

from app.modules.conversion.document_text import Blocks
from app.modules.conversion.docx_text import from_docx
from app.modules.conversion.number_formats import Shown, number
from app.modules.conversion.pptx_text import from_pptx
from app.modules.conversion.registry import Markdown
from app.modules.conversion.texts import MAX_CHARS
from app.modules.conversion.xlsx_text import from_xlsx
from tests.support.documents import cell, docx, para, pptx, run, shape, xlsx

NUMBERED = (
    '<w:abstractNum w:abstractNumId="7">'
    '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/>'
    "</w:lvl>"
    '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/>'
    '<w:lvlText w:val="%1.%2)"/></w:lvl></w:abstractNum>'
    '<w:abstractNum w:abstractNumId="8"><w:lvl w:ilvl="0"><w:start w:val="4"/>'
    '<w:numFmt w:val="upperRoman"/><w:lvlText w:val="§ %1"/></w:lvl></w:abstractNum>'
    '<w:num w:numId="1"><w:abstractNumId w:val="7"/></w:num>'
    '<w:num w:numId="2"><w:abstractNumId w:val="7"/><w:lvlOverride w:ilvl="0">'
    '<w:startOverride w:val="1"/></w:lvlOverride></w:num>'
    '<w:num w:numId="3"><w:abstractNumId w:val="8"/></w:num>'
)


def _word(body: str, **parts: str) -> Markdown:
    return from_docx(io.BytesIO(docx(body, **parts)))


def _listed(text: str, number: int, level: int = 0) -> str:
    return para(text, f'<w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="{number}"/></w:numPr>')


def _sheet(rows: str) -> Markdown:
    return from_xlsx(io.BytesIO(xlsx([("Blatt", "visible", rows)])))


def test_word_lists_keep_their_numbers_as_word_counts_them() -> None:
    body = (
        _listed("a", 1) + _listed("b", 1) + _listed("tief", 1, 1) + para("Zwischen")
        + _listed("c", 1) + _listed("neu", 2) + _listed("Zweck", 3) + _listed("Ort", 3)
    )  # fmt: skip
    text = _word(body, numbering=NUMBERED).text
    assert text == (
        "1. a\n2. b\n    - 2\\.a) tief\n\nZwischen\n\n3. c\n1. neu\n- § IV Zweck\n- § V Ort"
    )


def test_a_list_begins_at_its_first_level_and_goes_down_one_at_a_time() -> None:
    blocks = Blocks()
    for depth in (3, 5, 0):
        blocks.item("x", depth)
    blocks.paragraph("Text")
    blocks.item("y", 2)
    assert blocks.markdown().text == "- x\n    - x\n- x\n\nText\n\n- y"


def test_word_headings_are_told_by_the_name_of_their_style() -> None:
    style = '<w:style w:styleId="berschrift1"><w:name w:val="heading 1"/></w:style>'
    found = _word(para("Ziele", '<w:pStyle w:val="berschrift1"/>'), styles=style)
    assert found.text == "# Ziele"


def test_word_signs_fractions_and_empty_columns() -> None:
    box = '<w:p><w:r><w:sym w:font="Wingdings" w:char="F0FE"/></w:r>' + run(" ja") + "</w:p>"
    half = f"<w:p><w:f><w:num>{run('1')}</w:num><w:den>{run('2')}</w:den></w:f></w:p>"
    assert _word(box + half).text == "☒ ja\n\n1/2"
    first = f"<w:tr><w:tc>{para('a')}</w:tc><w:tc>{para('b')}</w:tc></w:tr>"
    later = f'<w:tr><w:trPr><w:gridBefore w:val="1"/></w:trPr><w:tc>{para("c")}</w:tc></w:tr>'
    assert _word(f"<w:tbl>{first}{later}</w:tbl>").text.endswith("|  | c |")


def test_a_frame_around_a_text_is_no_table_and_not_cut() -> None:
    long = "Wort " * 3000
    body = f"<w:tbl><w:tr><w:tc>{para('Hinweis')}{para(long)}</w:tc></w:tr></w:tbl>"
    assert _word(body) == Markdown(f"Hinweis\n\n{long.strip()}", False)


@pytest.mark.parametrize("last", ["Ende", "x" * 100])
def test_what_no_longer_fits_is_said(last: str) -> None:
    blocks = Blocks()
    for _ in range(MAX_CHARS // 4):
        blocks.item("x", 0)
    assert blocks.markdown().truncated is False
    blocks.paragraph("y" * 10)
    blocks.paragraph(last)
    assert blocks.markdown().truncated is True


def test_a_list_as_long_as_a_page_is_whole() -> None:
    blocks = Blocks()
    for _ in range(MAX_CHARS // 4):  # "- x" and a line's end each
        blocks.item("x", 0)
    assert blocks.markdown().text.count("- x") == MAX_CHARS // 4


def test_columns_count_from_the_first_that_is_used() -> None:
    far = "".join(cell(f"{name}1", "7") for name in ("AZ", "BA", "CW"))
    found = _sheet(f'<row r="1">{far}</row>')
    assert found.truncated is False and found.text.count("7") == 3
    wide = "".join(cell(f"{name}1", "7") for name in ("A", "CW"))
    assert _sheet(f'<row r="1">{wide}</row>').truncated is True


def test_a_far_cell_before_a_near_one_is_said_and_costs_no_memory() -> None:
    rows = f'<row r="1">{cell("XFD1", "7")}</row><row r="2">{cell("A2", "8")}</row>'
    found = _sheet(rows)
    assert found.truncated is True and "8" in found.text


def test_a_formula_nobody_reckoned_is_said() -> None:
    for open_ in ('<c r="A1"><f>1+1</f></c>', '<c r="A1"><f>1+1</f><v/></c>'):
        assert _sheet(f'<row r="1">{open_}{cell("B1", "3")}</row>').truncated is True
    empty = '<c r="A1" t="str"><f>IF(1,"")</f><v></v></c>'
    assert _sheet(f'<row r="1">{empty}{cell("B1", "3")}</row>').truncated is False


@pytest.mark.parametrize(
    ("stored", "shown"),
    [
        ("12345678901234567", "12345678901234567"),
        ("0.30000000000000004", "0.3"),
        ("1234567890.1200001", "1234567890.12"),
    ],
)
def test_a_long_number_keeps_its_digits(stored: str, shown: str) -> None:
    assert number(stored, Shown.NUMBER, from_1904=False) == shown


def test_powerpoint_notes_and_drawings_are_read_and_a_chart_is_said() -> None:
    note = shape([("Hier Pause machen", 0)]) + shape([("3", 0)], "sldNum")
    point = "<p:pt><p:t><a:p><a:r><a:t>{}</a:t></a:r></a:p></p:t></p:pt>"
    drawing = point.format("Planen") + point.format("Bauen")
    slides = [shape([("Ablauf", 0)], "title")]

    def read(**beside: str) -> Markdown:
        return from_pptx(io.BytesIO(pptx(slides, beside=beside)))

    found = read(diagramData=drawing, notesSlide=note)
    assert found == Markdown("## Ablauf\n\n- Planen\n- Bauen\n\n> Hier Pause machen", False)
    assert read(chart="") == Markdown("## Ablauf", True)
    hidden = pptx(slides, hidden=[0], beside={"notesSlide": note})
    assert from_pptx(io.BytesIO(hidden)).text == ""
