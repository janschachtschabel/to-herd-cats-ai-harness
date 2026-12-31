"""The two lanes of the conversion (plan M5 rest, decision 12, task 8; spec 2026-12-30),
pure:

- `text`: worked off by the ordinary worker, each file in a bounded child: text,
  Markdown, CSV and HTML (`registry.IN_A_CHILD`), and, while HERD_CONVERT_DOCLING is
  off, PDF, DOCX, XLSX and PPTX too, read for their text alone (`documents.py`);
- `docling`: PDF and Office files while HERD_CONVERT_DOCLING is on, worked off by the
  role `convert` (`app/convert/main.py`, an image of its own; layout, tables, scanned
  pages). Without that role such a row waits; the ordinary worker never takes one."""

from enum import StrEnum

from app.modules.conversion.registry import IN_A_CHILD


class Lane(StrEnum):
    TEXT = "text"
    DOCLING = "docling"


_OFFICE = "application/vnd.openxmlformats-officedocument."
DOCUMENT_TYPES = frozenset(
    {
        "application/pdf",
        f"{_OFFICE}wordprocessingml.document",
        f"{_OFFICE}spreadsheetml.sheet",
        f"{_OFFICE}presentationml.presentation",
    }
)
CONVERTIBLE = IN_A_CHILD | DOCUMENT_TYPES  # the types that get a conversion row


def lane_of(mime: str, *, docling: bool) -> Lane | None:
    """The lane of a type, `docling` the switch; None for a type never converted."""
    if mime in DOCUMENT_TYPES:
        return Lane.DOCLING if docling else Lane.TEXT
    return Lane.TEXT if mime in IN_A_CHILD else None
