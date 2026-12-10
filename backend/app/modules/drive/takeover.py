"""A Drive file taken over as a page (plan M11 decision 10, task 6): the converters'
register and the reading of a file's text, which task 17's `read_drive_file` shares.

- `CONVERTERS` maps a file's MIME type to a `Converter` (bytes → `Markdown(text,
  truncated)`, pure, run in a worker thread): now Google Docs (Google's export
  `text/markdown`), Google Sheets (export `text/csv`, the first sheet as a table of at
  most 500 rows, `tables.py`), Google Slides (export `text/plain`), and files
  `text/markdown`, `text/plain` and `text/html` (`texts.py`). Google's own types are
  exported as `EXPORTS` says, every other file read whole (`alt=media`). M5 task 11
  registers Docling for PDF and Office here (`register`), without changing `drive`;
  until then such a file answers 422 `drive.conversion_unavailable`, as a folder does.
- `text_of(client, file, max_bytes)`: what is not convertible is refused before
  anything is read; the export or the file's bytes at most `max_bytes`
  (`HERD_DRIVE_READ_MAX_BYTES`, 5 MiB; a size Google states beyond it is refused before
  asking, a longer answer when it is counted: 413 `drive.file_too_large`). A file
  Google no longer gives this access is `FileUnavailable`. Called with no transaction
  open (I5).

The service is `taking_over.TakeOver`."""

import asyncio
from collections.abc import Callable

from app.core.errors import AppError, ValidationFailed
from app.core.google_api import TooLarge
from app.modules.drive import tables, texts
from app.modules.drive.client import DriveClient
from app.modules.drive.remote import RemoteFile
from app.modules.drive.texts import Markdown

__all__ = [
    "CONVERTERS",
    "EXPORTS",
    "Converter",
    "FileTooLarge",
    "Markdown",
    "convertible",
    "register",
    "text_of",
    "unavailable",
]

Converter = Callable[[bytes], Markdown]

DOC = "application/vnd.google-apps.document"
SHEET = "application/vnd.google-apps.spreadsheet"
SLIDES = "application/vnd.google-apps.presentation"

# Google's own types are exported as these; every other file is read as it is.
EXPORTS: dict[str, str] = {DOC: "text/markdown", SHEET: "text/csv", SLIDES: "text/plain"}

CONVERTERS: dict[str, Converter] = {
    DOC: texts.from_markdown,
    SHEET: tables.from_csv,
    SLIDES: texts.from_text,
    "text/markdown": texts.from_markdown,
    "text/x-markdown": texts.from_markdown,
    "text/plain": texts.from_text,
    "text/html": texts.from_html,
}


class FileTooLarge(AppError):
    status_code = 413
    code = "drive.file_too_large"


def unavailable() -> ValidationFailed:
    return ValidationFailed("No converter for this type", code="drive.conversion_unavailable")


def register(mime: str, converter: Converter) -> None:
    """A converter for files of `mime` (M5 task 11: Docling for PDF and Office)."""
    CONVERTERS[mime] = converter


def convertible(file: RemoteFile) -> bool:
    return convertible_type(file.mime, is_folder=file.is_folder)


def convertible_type(mime: str, *, is_folder: bool) -> bool:
    """Whether a file of this type can be taken over now: the answers of links and
    listings say it (`convertible`), so the interface never keeps a copy of the
    register (review M11 R7-4)."""
    return not is_folder and mime in CONVERTERS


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
