"""Word, Excel and PowerPoint files without the add-on service (spec 2026-12-30)."""

import io
import zipfile

import pytest

from app.modules.conversion import office_limits, tables, texts
from app.modules.conversion.docx_text import from_docx
from app.modules.conversion.office_xml import Broken
from app.modules.conversion.pptx_text import from_pptx
from app.modules.conversion.registry import Markdown
from app.modules.conversion.xlsx_text import from_xlsx
from tests.support.documents import cell, docx, package, para, pptx, run, shape, xlsx

STYLES = (
    '<w:style w:styleId="H2"><w:name w:val="heading 2"/>'
    '<w:pPr><w:outlineLvl w:val="1"/></w:pPr></w:style>'
    '<w:style w:styleId="Own"><w:basedOn w:val="H2"/></w:style>'
    '<w:style w:styleId="T"><w:name w:val="Title"/></w:style>'
)
LISTED = '<w:numPr><w:ilvl w:val="{}"/><w:numId w:val="3"/></w:numPr>'


def _word(body: str, **parts: str) -> Markdown:
    return from_docx(io.BytesIO(docx(body, **parts)))


def test_word_headings_by_their_style_and_lists_by_their_level() -> None:
    body = (
        para("Bericht", '<w:pStyle w:val="T"/>')
        + para("Ziele", '<w:pStyle w:val="Own"/>')
        + para("# Größe")
        + para("eins", LISTED.format(0))
        + para("innen", LISTED.format(1))
    )
    expected = "# Bericht\n\n## Ziele\n\n\\# Größe\n\n- eins\n    - innen"
    assert _word(body, styles=STYLES) == Markdown(expected, False)


def test_word_tables_with_a_merged_cell_and_several_paragraphs() -> None:
    wide = f'<w:tc><w:tcPr><w:gridSpan w:val="2"/></w:tcPr>{para("breit")}</w:tc>'
    one = f"<w:tc>{para('a')}{para('b')}</w:tc>"
    body = f"<w:tbl><w:tr>{wide}</w:tr><w:tr>{one}<w:tc>{para('x|y')}</w:tc></w:tr></w:tbl>"
    lines = _word(body).text.split("\n")
    assert [line.count("|") - line.count("\\|") for line in lines] == [3, 3, 3]
    assert "breit" in lines[0] and "a b" in lines[2] and "x\\|y" in lines[2]


def test_word_leaves_out_what_a_reader_does_not_see() -> None:
    body = (
        f"<w:p>{run('da ')}{run('versteckt', '<w:vanish/>')}"
        f"<w:del><w:r><w:delText>gelöscht</w:delText></w:r></w:del>"
        f"<w:ins>{run('neu')}</w:ins><w:moveFrom>{run('fort')}</w:moveFrom></w:p>"
    )
    assert _word(body).text == "da neu"


def test_word_footnotes_stand_at_the_end() -> None:
    body = f'<w:p>{run("Satz")}<w:r><w:footnoteReference w:id="2"/></w:r></w:p>'
    notes = (
        f'<w:footnote w:type="separator" w:id="-1">{para("-")}</w:footnote>'
        f'<w:footnote w:id="2">{para("Quelle")}</w:footnote>'
    )
    first, last = _word(body, footnotes=notes).text.split("\n\n")[:1] + ["Quelle"]
    assert "2" in first and _word(body, footnotes=notes).text.endswith(last)


def test_a_damaged_word_file_keeps_what_came_before_and_is_not_empty() -> None:
    def cut_off(body: str) -> bytes:
        part = f'<w:document xmlns:w="w">{body}<w:p'
        return package("word/document.xml", {"word/document.xml": part})

    assert from_docx(io.BytesIO(cut_off(para("davor")))) == Markdown("davor", True)
    with pytest.raises(Broken):
        from_docx(io.BytesIO(cut_off("")))


def _excel(rows: str, **parts: object) -> str:
    return from_xlsx(io.BytesIO(xlsx([("Plan", "visible", rows)], **parts))).text  # type: ignore[arg-type]


def test_excel_values_as_the_sheet_shows_them() -> None:
    formats = (
        '<numFmts><numFmt numFmtId="164" formatCode="[h]:mm"/></numFmts><cellXfs>'
        + "".join(f'<xf numFmtId="{n}"/>' for n in (0, 14, 22, 20, 9, 164))
        + "</cellXfs>"
    )
    row = (
        cell("B2", "0", kind="s")
        + cell("C2", "46386", style=1)
        + cell("D2", "46386.5", style=2)
        + cell("E2", "0.75", style=3)
        + cell("F2", "0.19", style=4)
        + cell("G2", "1.5", style=5)
        + cell("H2", "0.30000000000000004")
        + cell("I2", "1", kind="b")
        + '<c r="J2"><f>SUM(A1:A9)</f><v>7</v></c>'
    )
    shown = _excel(f"<row>{row}</row>", strings=["Größe"], formats=formats)
    assert shown.startswith("## Plan\n\n| Größe |")  # begins at the first column used
    for value in ("2026-12-30", "2026-12-30 12:00", "18:00", "19 %", "36:00:00", "0.3", "TRUE"):
        assert f"| {value} |" in shown, value
    assert "SUM" not in shown and "| 7 |" in shown


def test_excel_hidden_sheets_are_left_out_and_empty_cells_kept_in_place() -> None:
    rows = "<row>" + cell("A1", "1") + cell("C1", "3") + "</row>"
    data = xlsx([("Offen", "visible", rows), ("Zu", "hidden", rows), ("Leer", "visible", "")])
    found = from_xlsx(io.BytesIO(data))
    assert "Zu" not in found.text and "Leer" not in found.text
    assert found.text.split("\n")[2].split("|")[1:4] == [" 1 ", "  ", " 3 "]
    assert found.truncated is False


def test_excel_a_long_sheet_is_cut_and_says_so() -> None:
    rows = "".join(f"<row>{cell('A1', '1')}</row>" for _ in range(tables.MAX_DOCUMENT_ROWS + 5))
    found = from_xlsx(io.BytesIO(xlsx([("Lang", "visible", rows)])))
    assert found.truncated is True
    assert found.text.count("\n| 1 |") == tables.MAX_DOCUMENT_ROWS + 1  # and its head


def test_powerpoint_slides_in_order_with_titles_lists_and_tables() -> None:
    table = (
        "<p:graphicFrame><a:tbl><a:tr><a:tc><a:p><a:r><a:t>Kopf</a:t></a:r></a:p></a:tc></a:tr>"
        "<a:tr><a:tc><a:p><a:r><a:t>Wert</a:t></a:r></a:p></a:tc></a:tr></a:tbl></p:graphicFrame>"
    )
    first = (
        shape([("Überblick", 0)], "ctrTitle")
        + shape([("eins", 0), ("innen", 1)])
        + shape([("Seite 1", 0)], "sldNum")
        + table
    )
    data = pptx([first, shape([("geheim", 0)]), shape([("frei", 0)], None)], hidden=[1])
    text = from_pptx(io.BytesIO(data)).text
    assert text.startswith("## Überblick\n\n- eins\n    - innen\n\n| Kopf |")
    assert "| Wert |" in text and text.endswith("frei")
    assert "geheim" not in text and "Seite 1" not in text


READERS = [(from_docx, docx("")), (from_xlsx, xlsx([])), (from_pptx, pptx([]))]


@pytest.mark.parametrize(("reader", "empty"), READERS)
def test_an_office_file_without_text_is_empty(reader, empty) -> None:  # type: ignore[no-untyped-def]
    assert reader(io.BytesIO(empty)) == Markdown("", False)


@pytest.mark.parametrize("reader", [from_docx, from_xlsx, from_pptx])
def test_no_archive_and_an_archive_of_something_else_are_refused(reader) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(office_limits.Unreadable):
        reader(io.BytesIO(b"PK\x03\x04 nichts"))
    other = io.BytesIO()
    with zipfile.ZipFile(other, "w") as made:
        made.writestr("a.txt", "a")
    with pytest.raises(Broken):
        reader(other)


def test_an_entity_is_never_expanded() -> None:
    part = (
        '<!DOCTYPE x [<!ENTITY a SYSTEM "file:///etc/passwd">]>'
        f'<w:document xmlns:w="w">{para("&a;")}</w:document>'
    )
    with pytest.raises(Broken):
        from_docx(io.BytesIO(package("word/document.xml", {"word/document.xml": part})))


def test_a_very_long_text_is_cut_at_a_pages_length() -> None:
    found = _word(para("wort " * 1000) * 100)
    assert found.truncated and len(found.text) <= texts.MAX_CHARS
