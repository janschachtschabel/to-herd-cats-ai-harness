"""One converter register for Drive files and page attachments (plan M5 rest, decision
1): `conversion.registry` holds it, `drive/takeover` passes it through (the same
dict) and adds Google's own three types; a CSV file converts as a table."""

from app.modules.conversion import registry, tables, texts
from app.modules.wiki.models import MAX_CONTENT_CHARS


def test_drive_and_attachments_share_one_register() -> None:
    from app.modules.drive import takeover  # noqa: PLC0415

    assert takeover.CONVERTERS is registry.CONVERTERS
    assert takeover.register is registry.register
    assert takeover.Markdown is registry.Markdown
    for mime in (takeover.DOC, takeover.SHEET, takeover.SLIDES, "text/csv"):
        assert mime in registry.CONVERTERS


def test_the_register_holds_the_four_text_types_and_no_other_file() -> None:
    for mime in ("text/plain", "text/markdown", "text/csv", "text/html"):
        assert registry.convertible_type(mime)
    for mime in ("application/json", "image/png", "application/zip", "application/pdf"):
        assert not registry.convertible_type(mime)
    assert not registry.convertible_type("text/plain", is_folder=True)


def test_a_csv_file_converts_as_a_table() -> None:
    found = registry.CONVERTERS["text/csv"]("Name,Menge\nÄpfel,3\n".encode())
    assert found == registry.Markdown(
        "| Name | Menge |\n| --- | --- |\n| Äpfel | 3 |", False
    )
    assert registry.CONVERTERS["text/csv"] is tables.from_csv


def test_a_text_is_cut_at_a_pages_length() -> None:
    assert texts.MAX_CHARS == MAX_CONTENT_CHARS
