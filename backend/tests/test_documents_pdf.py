"""A PDF's own text without the add-on service (spec 2026-12-30)."""

import io

import pytest

from app.modules.conversion.document_text import Protected
from app.modules.conversion.pdf_text import _letters, from_pdf
from app.modules.conversion.registry import Markdown
from tests.support.documents import form_pdf, pdf, protected_pdf, scanned_pdf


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


def test_what_was_filled_into_a_form_follows_the_pages() -> None:
    filled = {"Name": "Erika Muster", "Einverstanden": True, "Ort": "", "Kennwort": "geheim"}
    assert _read(form_pdf("Antrag", filled)) == Markdown(
        "Antrag\n\nName: Erika Muster\n\nEinverstanden: ☒", False
    )


def test_ligatures_become_letters_and_a_fonts_own_signs_go() -> None:
    assert _letters("O\ufb03ce \ufb01nden \uf0b7 m² ½") == "Office finden   m² ½"
    assert _letters("\ufee3\ufeae\ufea3\ufe92\ufe8e") == "مرحبا"


def test_a_stamped_scan_says_that_text_is_missing_and_a_logo_does_not() -> None:
    assert _read(scanned_pdf("Eingang 3. Mai", 1240, 1754)) == Markdown("Eingang 3. Mai", True)
    assert _read(scanned_pdf("Eingang 3. Mai", 800, 1000)).truncated is True  # stretched
    assert _read(scanned_pdf("Kurzer Brief", 300, 90)).truncated is False
    assert _read(scanned_pdf("Wort " * 60, 1240, 1754)).truncated is False
