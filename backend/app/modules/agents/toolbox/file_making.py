"""The file a call asks for, made and stored before the call's transaction opens
(`ToolSpec.ahead`): rendering works in a thread, and the store writes with no transaction
open, as for an upload (`AttachmentService._store`). Its tombstone is committed first, so
a file no row comes to name (the call refused, waiting for a release, its worker lost)
goes with the worker's cleanup. Rendering and storing have no effect anybody sees: the
row, and with it the file's page, is the tool's alone (`file_writing.py`).

Nothing is raised for a bad argument or a store that fails: the tool words it."""

import asyncio
import hashlib
import logging
import re
import uuid
from collections.abc import AsyncIterator, Callable

from app.core.clock import WallClock
from app.core.config import get_settings
from app.core.plain_text import one_line
from app.core.storage import StorageUnavailable, get_storage
from app.core.storage_tombstones import bury
from app.modules.agents.toolbox.base import Units
from app.modules.agents.toolbox.file_args import (
    CreateDocumentArgs,
    CreateSpreadsheetArgs,
    FileArgs,
    SheetArgs,
)
from app.modules.office.document import DocumentProblem, docx
from app.modules.office.docx_styles import Language
from app.modules.office.formulas import CellProblem
from app.modules.office.sheets import Column, Sheet, SheetProblem
from app.modules.office.spreadsheet import xlsx
from app.modules.users.repository import UserRepository
from app.modules.wiki.attachments import StoredAhead, storage_key
from app.modules.wiki.filetypes import DOCX, XLSX
from app.modules.wiki.media import FileType

logger = logging.getLogger(__name__)

NOT_STORED = "The file could not be stored just now. Try again later."
TOO_LARGE = "The file would be larger than a file may be here. Make it shorter."
NAME_CHARS = 150
_TABOO = re.compile(r'[<>:"/\\|?*]+')  # no Windows name holds them


async def document(
    units: Units, org_id: uuid.UUID, asker: uuid.UUID, args: CreateDocumentArgs
) -> StoredAhead | str:
    async with units() as session:
        locale = await UserRepository(session).locale_of(org_id, asker)
    language: Language = "en" if locale == "en" else "de"
    now = WallClock().now()

    def make() -> bytes:
        return docx(args.title, args.content_md, language=language, now=now)

    return await _made(units, org_id, args, DOCX, make)


async def spreadsheet(
    units: Units, org_id: uuid.UUID, _asker: uuid.UUID, args: CreateSpreadsheetArgs
) -> StoredAhead | str:
    def make() -> bytes:
        return xlsx(args.title, [_sheet(one) for one in args.sheets])

    return await _made(units, org_id, args, XLSX, make)


def _sheet(one: SheetArgs) -> Sheet:
    columns = [Column(c.title, c.format, c.total) for c in one.columns]
    return Sheet(one.name, columns, one.rows, one.total_label)


def file_name(args: FileArgs, extension: str) -> str:
    """The name asked for, else the title, with the kind's ending."""
    name = one_line(_TABOO.sub("-", args.file_name or args.title))
    if name.lower().endswith(f".{extension}"):
        name = name[: -len(extension) - 1]
    name = name[:NAME_CHARS].strip(" .-")
    return f"{name or 'Datei'}.{extension}"


async def _made(
    units: Units, org_id: uuid.UUID, args: FileArgs, kind: FileType, make: Callable[[], bytes]
) -> StoredAhead | str:
    try:
        data = await asyncio.to_thread(make)
    except (CellProblem, DocumentProblem, SheetProblem) as exc:  # worded for the model
        return str(exc)
    if len(data) > get_settings().attachment_max_bytes:
        return TOO_LARGE
    sha256 = hashlib.sha256(data).hexdigest()
    key = storage_key(org_id, sha256)
    async with units() as session:
        await bury(session, org_id, [key])
    try:
        await get_storage().put(key, _whole(data), size=len(data), sha256=sha256)
    except (OSError, StorageUnavailable) as exc:
        logger.warning("agents.file_not_stored", extra={"error": type(exc).__name__})
        return NOT_STORED
    (extension,) = kind.extensions
    return StoredAhead(file_name(args, extension), kind.mime, len(data), sha256, key)


async def _whole(data: bytes) -> AsyncIterator[bytes]:
    yield data
