"""The register of PDF and Office files read without an add-on (spec 2026-12-30), pure.
Apart from `registry.CONVERTERS`, which Drive's take-over runs in process: these run in
the bounded child alone (`child.py`), as a file of a kind that complex may be hostile.
Each takes the open file and gives `Markdown`; `document_text.Protected` for one that
asks for a password."""

from collections.abc import Callable
from typing import IO

from app.modules.conversion.docx_text import from_docx
from app.modules.conversion.pdf_text import from_pdf
from app.modules.conversion.pptx_text import from_pptx
from app.modules.conversion.texts import Markdown
from app.modules.conversion.xlsx_text import from_xlsx

_OFFICE = "application/vnd.openxmlformats-officedocument."
DOCUMENTS: dict[str, Callable[[IO[bytes]], Markdown]] = {
    "application/pdf": from_pdf,
    f"{_OFFICE}wordprocessingml.document": from_docx,
    f"{_OFFICE}spreadsheetml.sheet": from_xlsx,
    f"{_OFFICE}presentationml.presentation": from_pptx,
}
MAX_BYTES = 25 * 1024 * 1024  # of one document: an attachment's largest size by default
