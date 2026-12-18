"""The one register of converters (plan M5 rest, decision 1), pure: a file's MIME type
→ a `Converter` (bytes → `Markdown(text, truncated)`, at most `texts.MAX_CHARS`).

It holds the files the app converts itself: `text/plain`, `text/markdown` (also
`text/x-markdown`), `text/csv` (`tables.from_csv`) and `text/html` (through
`core/html_text`). `drive/takeover.py` passes the same dict through and registers
Google's own three types on import (`register`); Docling (plan M5 rest, part B) runs in
a role of its own and never registers here. A type without a converter is never
converted: no state, no error (decision 2)."""

from collections.abc import Callable

from app.modules.conversion import tables, texts
from app.modules.conversion.texts import Markdown

__all__ = ["CONVERTERS", "Converter", "Markdown", "convertible_type", "register"]

Converter = Callable[[bytes], Markdown]

CONVERTERS: dict[str, Converter] = {
    "text/markdown": texts.from_markdown,
    "text/x-markdown": texts.from_markdown,
    "text/plain": texts.from_text,
    "text/csv": tables.from_csv,
    "text/html": texts.from_html,
}


def register(mime: str, converter: Converter) -> None:
    """A converter for files of `mime` (Drive: Google's own types)."""
    CONVERTERS[mime] = converter


def convertible_type(mime: str, *, is_folder: bool = False) -> bool:
    """Whether a file of this type converts: the answers of Drive links and listings say
    it (`convertible`), so the interface never keeps a copy of the register (review M11
    R7-4)."""
    return not is_folder and mime in CONVERTERS
