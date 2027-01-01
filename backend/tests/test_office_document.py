"""Word files as a reader finds them (spec 2027-01-01): read back with the app's own
reader, and looked at where that leaves something out."""

import zipfile
from datetime import UTC, datetime
from io import BytesIO
from xml.etree import ElementTree

import pytest

from app.modules.conversion.docx_text import from_docx
from app.modules.office.document import MAX_CHARS, DocumentProblem, docx

NOW = datetime(2027, 1, 1, 12, tzinfo=UTC)
TEXT = """# Bericht

Ein **fetter** und *kursiver* Satz mit `Code`
und ~~Altem~~.

## Punkte

- eins
- zwei
  1. innen
  2. noch eins
- [x] erledigt

3. drei
4. vier

> Zitat

| Name | Betrag |
| :--- | ---: |
| Miete | 1.000 € |
| a \\| b | 2 |

```
if x:
    y
```

[Seite](https://example.com/?a=1&b=2) ![Bild](https://example.com/x.png)
"""


def _file(markdown: str, title: str = "Bericht") -> bytes:
    return docx(title, markdown, language="de", now=NOW)


def _part(file: bytes, name: str) -> str:
    with zipfile.ZipFile(BytesIO(file)) as package:
        return package.read(name).decode()


def test_a_text_is_read_back_as_it_was_written() -> None:
    text = from_docx(BytesIO(_file(TEXT))).text
    for line in (
        "## Punkte",
        "- eins",
        "3. drei",
        "4. vier",
        "| Name | Betrag |",
        "| Miete | 1.000 € |",
        "1. innen",
        "☑ erledigt",
        "Zitat",
        "Bild",
    ):
        assert line in text, line
    document = _part(_file(TEXT), "word/document.xml")
    assert '<w:b/></w:rPr><w:t xml:space="preserve">fetter</w:t>' in document
    assert "    y</w:t>" in document
    assert 'Target="https://example.com/?a=1&amp;b=2"' in _part(
        _file(TEXT), "word/_rels/document.xml.rels"
    )
    assert text.count("Bericht") == 1  # the title stands once


def test_every_part_is_well_formed_and_nothing_is_fetched() -> None:
    file = _file(TEXT)
    with zipfile.ZipFile(BytesIO(file)) as package:
        assert package.testzip() is None
        for name in package.namelist():
            ElementTree.fromstring(package.read(name))  # noqa: S314  our own file
    assert "x.png" not in _part(file, "word/_rels/document.xml.rels")
    assert "<w:tblHeader/>" in _part(file, "word/document.xml")


def test_two_numbered_lists_count_each_for_themselves() -> None:
    text = from_docx(BytesIO(_file("1. a\n2. b\n\nText\n\n1. c\n"))).text
    assert "1. c" in text


@pytest.mark.parametrize(
    "address",
    ["javascript:alert(1)", "file:///etc/passwd", "/pages/1", "#oben", "data:text/html,x"],
)
def test_other_addresses_keep_their_words_alone(address: str) -> None:
    file = _file(f"[Wort]({address})")
    assert "Hyperlink" not in _part(file, "word/document.xml")
    assert "Wort" in _part(file, "word/document.xml")


def test_signs_xml_has_no_place_for_are_left_out() -> None:
    file = _file('a\x00b\x0bc\ud800d\ufffee <w:p> & "x"', title='<x> & "y"\x01')
    document = _part(file, "word/document.xml")
    ElementTree.fromstring(document)  # noqa: S314  our own file
    assert "&lt;w:p&gt; &amp;" in document


def test_table_columns_fill_the_text_exactly() -> None:
    document = _part(_file("|a|b|c|\n|-|-|-|\n|x|" + "lang " * 30 + "|y|"), "word/document.xml")
    root = ElementTree.fromstring(document)  # noqa: S314  our own file
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    assert sum(int(column.get(f"{w}w", "0")) for column in root.iter(f"{w}gridCol")) == 9070


def test_what_is_too_large_is_refused() -> None:
    with pytest.raises(DocumentProblem):
        _file("a" * (MAX_CHARS + 1))
    with pytest.raises(DocumentProblem):
        _file("|" + "a|" * 41 + "\n|" + "-|" * 41)


@pytest.mark.parametrize(
    "text",
    [
        "[" * MAX_CHARS,
        "- " * (MAX_CHARS // 2),
        ("> " * 15 + "a\n\n") * (MAX_CHARS // 33),
        "|" + "a|" * 40 + "\n|" + "-|" * 40 + "\n" + "x\n" * 49_000,
        "1. a\n\nb\n\n" * (MAX_CHARS // 9),
        "`" * MAX_CHARS,
        "*a_" * (MAX_CHARS // 3),
        "\t" * 99_000 + "x",
        "0. a",
        "999999999. a",
        "- \n- a",
        "-     code",
    ],
)
def test_odd_texts_make_a_bounded_file(text: str) -> None:
    file = _file(text)
    with zipfile.ZipFile(BytesIO(file)) as package:
        assert sum(part.file_size for part in package.infolist()) < 60_000_000
    ElementTree.fromstring(_part(file, "word/document.xml"))  # noqa: S314  our own file


def test_a_deep_list_keeps_its_words_or_is_refused() -> None:
    """Review of 1 Jan 2027, finding 8: what lay deeper was left out without a word."""
    deep = "\n".join("  " * level + f"- Ebene{level}" for level in range(18))
    assert "Ebene17" in _part(_file(deep), "word/document.xml")
    with pytest.raises(DocumentProblem, match="nested"):
        _file("\n".join("  " * level + f"- Ebene{level}" for level in range(25)))
    with pytest.raises(DocumentProblem, match="nested"):
        _file(">" * 100 + " a")


def test_an_empty_item_is_counted() -> None:
    assert _part(_file("1. a\n2.\n3. c"), "word/document.xml").count("<w:numPr>") == 3


def test_an_item_that_begins_with_a_list_or_a_table_is_numbered_above_it() -> None:
    nested = _part(_file("1. - x\n   - y\n2. z"), "word/document.xml")
    assert nested.count("<w:numPr>") == 4
    assert nested.index('<w:numId w:val="2"/>') < nested.index("x</w:t>")
    table = _part(_file("1. |a|\n   |-|\n   |b|\n2. z"), "word/document.xml")
    assert table.count("<w:numPr>") == 2
    assert table.index("<w:numPr>") < table.index("<w:tbl>")
