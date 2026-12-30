"""A PDF's own text without the add-on service (spec 2026-12-30)."""

import io

import pytest

from app.modules.conversion.document_text import Protected
from app.modules.conversion.pdf_text import from_pdf
from app.modules.conversion.registry import Markdown
from tests.support.documents import pdf, protected_pdf


def _read(data: bytes) -> Markdown:
    return from_pdf(io.BytesIO(data))


def test_each_page_in_order_with_umlauts_and_nothing_as_markup() -> None:
    found = _read(pdf([["Übergröße für Müßige", "* kein Punkt"], ["Seite zwei"]]))
    assert found == Markdown("Übergröße für Müßige\n\\* kein Punkt\n\nSeite zwei", False)


def test_a_word_divided_at_a_lines_end_is_whole_again() -> None:
    found = _read(pdf([["Die Grund-", "lage und die Vor-", "und Nachteile, E-Mail-", "Adresse"]]))
    assert "Grundlage" in found.text
    assert "Vor-\nund" in found.text and "E-Mail-\nAdresse" in found.text


def test_a_page_that_is_a_picture_says_that_text_is_missing() -> None:
    assert _read(pdf([["Text"], []], picture=True)) == Markdown("Text", True)
    assert _read(pdf([["Text"], []])) == Markdown("Text", False)  # an empty page is none


def test_a_scan_has_no_text() -> None:
    assert _read(pdf([[], []], picture=True)).text == ""


def test_a_password_is_asked_for_only_where_one_is_needed() -> None:
    assert _read(protected_pdf("")).text == "Geheim"
    with pytest.raises(Protected):
        _read(protected_pdf("sesam"))


def test_a_page_that_cannot_be_read_leaves_the_others() -> None:
    broken = pdf([["Eins"], ["Zwei"], ["Drei"]]).replace(b"/Contents 7 0 R", b"/Contents (77)  ")
    found = _read(broken)
    assert "Eins" in found.text and "Drei" in found.text
