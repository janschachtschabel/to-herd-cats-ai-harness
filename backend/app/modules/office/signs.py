"""Signs a file made here may hold."""

from app.core.markdown_escape import clean

_NO_XML = {0xFFFE: None, 0xFFFF: None}  # what XML 1.0 has no place for, `clean` aside


def plain(text: str) -> str:
    """`text` without control characters and what no XML file may hold."""
    return clean(text).translate(_NO_XML)
