"""The one register of converters (plan M5 rest, decision 1), pure: a file's MIME type
→ a `Converter` (bytes → `Markdown(text, truncated)`, at most `texts.MAX_CHARS`).

It holds the files the app converts itself: `text/plain`, `text/markdown` (also
`text/x-markdown`), `text/csv` (`tables.from_csv`) and `text/html` (through
`core/html_text`): `IN_A_CHILD`, the types `conversion/bounded.py` hands to its child,
which imports this module and nothing that registers more. `drive/takeover.py` passes
the same dict through and registers Google's own three types on import (`register`):
a converter registered so runs in process only, never under bounds (review M5 RA1-2),
and `register` refuses a built-in type. PDF and Office files are the role
`convert`'s (`docling_bounded.py`, the lane `docling`) and never registered here. A type without a converter is never
converted: no state, no error (decision 2)."""

from collections.abc import Callable

from app.modules.conversion import tables, texts
from app.modules.conversion.texts import Markdown

__all__ = ["CONVERTERS", "IN_A_CHILD", "Converter", "Markdown", "convertible_type", "register"]

Converter = Callable[[bytes], Markdown]

CONVERTERS: dict[str, Converter] = {
    "text/markdown": texts.from_markdown,
    "text/x-markdown": texts.from_markdown,
    "text/plain": texts.from_text,
    "text/csv": tables.from_csv,
    "text/html": texts.from_html,
}
IN_A_CHILD = frozenset(CONVERTERS)  # what the bounded child converts


def register(mime: str, converter: Converter) -> None:
    """A converter for files of `mime` (Drive: Google's own types), run in process only:
    `convert_bounded` never takes it (`IN_A_CHILD`). A built-in type is `ValueError`."""
    if mime in IN_A_CHILD:
        raise ValueError("a built-in type")
    CONVERTERS[mime] = converter


def convertible_type(mime: str, *, is_folder: bool = False) -> bool:
    """Whether a file of this type converts: the answers of Drive links and listings say
    it (`convertible`), so the interface never keeps a copy of the register (review M11
    R7-4)."""
    return not is_folder and mime in CONVERTERS
