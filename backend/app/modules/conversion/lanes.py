"""The two lanes of the conversion (plan M5 rest, decision 12, task 8), pure:

- `text`: the types the app converts itself in a bounded child (`registry.IN_A_CHILD`),
  worked off by the ordinary worker;
- `docling`: PDF, DOCX, XLSX and PPTX, queued only while `HERD_CONVERT_DOCLING` is on,
  for a role of its own that is not built yet: every configuration of Docling needs
  Pillow, whose licence (MIT-CMU) is not on the project's list. Until it is, such a
  row waits; the ordinary worker never takes one."""

from enum import StrEnum

from app.modules.conversion.registry import IN_A_CHILD


class Lane(StrEnum):
    TEXT = "text"
    DOCLING = "docling"


_OFFICE = "application/vnd.openxmlformats-officedocument."
DOCLING_TYPES = frozenset(
    {
        "application/pdf",
        f"{_OFFICE}wordprocessingml.document",
        f"{_OFFICE}spreadsheetml.sheet",
        f"{_OFFICE}presentationml.presentation",
    }
)


def types_of(*, docling: bool) -> frozenset[str]:
    """The types that get a conversion row; `docling`: the switch."""
    return IN_A_CHILD | DOCLING_TYPES if docling else IN_A_CHILD


def lane_of(mime: str) -> Lane | None:
    """The lane of a type, whatever the switch says; None for one never converted."""
    if mime in IN_A_CHILD:
        return Lane.TEXT
    return Lane.DOCLING if mime in DOCLING_TYPES else None
