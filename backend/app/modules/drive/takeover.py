"""A Drive file taken over as a page (plan M11 decision 10, task 6): the converters'
register and the reading of a file's text, which task 17's `read_drive_file` shares.

- `CONVERTERS` is `conversion/registry.CONVERTERS`, the one register page attachments
  share (plan M5 rest, decision 1; `Converter`, `Markdown`, `register`,
  `convertible_type` passed through): a file's MIME type → bytes → `Markdown(text,
  truncated)`, pure, run here in a worker thread. This module registers Google Docs
  (Google's export `text/markdown`), Google Sheets (export `text/csv`, always
  comma-separated, the first sheet as a table of at most 500 rows,
  `conversion/tables.from_sheet`) and Google Slides (export `text/plain`) on import;
  these three run in process only, never in the bounded child. The register holds
  files `text/markdown`, `text/plain`, `text/csv` (its delimiter found,
  `tables.from_csv`) and `text/html` (`conversion/texts.py`). Google's own types are
  exported as `EXPORTS` says, every other file read whole (`alt=media`). PDF and
  Office answer 422 `drive.conversion_unavailable`, as a folder does: converting them
  takes the role `convert`, which works on attachments, so they are copied to a page
  as one (`copying.py`, plan M5 rest decision 12).
- `text_of(client, file, max_bytes)`: what is not convertible is refused before
  anything is read; the export or the file's bytes at most `max_bytes`
  (`HERD_DRIVE_READ_MAX_BYTES`, 5 MiB; a size Google states beyond it is refused before
  asking, a longer answer when it is counted: 413 `drive.file_too_large`). A file
  Google no longer gives this access is `FileUnavailable`. Called with no transaction
  open (I5).

The service is `taking_over.TakeOver`."""

import asyncio

from app.core.errors import AppError, ValidationFailed
from app.core.google_api import TooLarge
from app.modules.conversion import tables, texts
from app.modules.conversion.registry import (
    CONVERTERS,
    Converter,
    Markdown,
    convertible_type,
    register,
)
from app.modules.drive.client import DriveClient
from app.modules.drive.remote import RemoteFile

__all__ = [
    "CONVERTERS",
    "EXPORTS",
    "Converter",
    "FileTooLarge",
    "Markdown",
    "convertible",
    "convertible_type",
    "register",
    "text_of",
    "unavailable",
]

DOC = "application/vnd.google-apps.document"
SHEET = "application/vnd.google-apps.spreadsheet"
SLIDES = "application/vnd.google-apps.presentation"

# Google's own types are exported as these; every other file is read as it is.
EXPORTS: dict[str, str] = {DOC: "text/markdown", SHEET: "text/csv", SLIDES: "text/plain"}

register(DOC, texts.from_markdown)
register(SHEET, tables.from_sheet)
register(SLIDES, texts.from_text)


class FileTooLarge(AppError):
    status_code = 413
    code = "drive.file_too_large"


def unavailable() -> ValidationFailed:
    return ValidationFailed("No converter for this type", code="drive.conversion_unavailable")


def convertible(file: RemoteFile) -> bool:
    return convertible_type(file.mime, is_folder=file.is_folder)


async def text_of(client: DriveClient, file: RemoteFile, max_bytes: int) -> Markdown:
    """The file's text as Markdown (see the module's docstring)."""
    converter = CONVERTERS.get(file.mime) if not file.is_folder else None
    if converter is None:
        raise unavailable()
    try:
        if file.mime in EXPORTS:
            data = await client.export(file, EXPORTS[file.mime], max_bytes)
        else:
            data = await client.download(file, max_bytes)
    except TooLarge:
        raise FileTooLarge(details={"max_bytes": max_bytes}) from None
    return await asyncio.to_thread(converter, data)
