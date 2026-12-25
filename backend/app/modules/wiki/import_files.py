"""The files of a Markdown import (`transfer.py`), stored before the import's one
transaction begins (audit AU3-3, AU3-6): each with its tombstone first and no transaction
open while the store writes (`AttachmentService.store_ahead`), so a slow store holds no
pooled connection and an import that fails afterwards leaves its files to the worker's
cleanup, never for good. A file whose page the archive does not hold is not stored; one
that is refused (type, size, name) is skipped with the reason.
"""

import asyncio
import zipfile
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass

from app.core.access import Actor
from app.core.errors import AppError
from app.core.slug import slugify
from app.core.storage import StorageUnavailable
from app.modules.wiki import archive
from app.modules.wiki.attachments import AttachmentService, StoredAhead
from app.modules.wiki.import_layout import ATTACHMENTS, SLUG_CHARS, Layout


@dataclass(frozen=True, slots=True)
class ImportFile:
    """A stored file of the archive and the path of the page it belongs to."""

    info: zipfile.ZipInfo
    page_path: str
    entry: str  # its name as the manifest gives it
    stored: StoredAhead


async def store_files(
    attachments: AttachmentService,
    actor: Actor,
    zipped: zipfile.ZipFile,
    found: Layout,
    skip: Callable[[zipfile.ZipInfo, str], None],
) -> list[ImportFile]:
    """Every file that may become an attachment, stored; `skip` hears of the others. The
    caller's transaction is committed. A store that fails, a full disk too, fails the
    import: only an entry the archive cannot give is `unreadable` (audit AU8-2)."""
    paths = {
        "/".join(file.slugs[:depth])
        for file in found.files
        for depth in range(1, len(file.slugs) + 1)
    }
    files = []
    for info, parts in found.attached:
        path = "/".join(slugify(p, max_length=SLUG_CHARS) for p in parts[:-1])
        if path not in paths:
            skip(info, "no_page")
            continue
        try:
            stored = await attachments.store_ahead(actor, parts[-1], entry_chunks(zipped, info))
        except Unreadable:
            skip(info, "unreadable")
            continue
        except StorageUnavailable:
            raise
        except AppError as error:
            skip(info, error.code.rpartition(".")[2])
            continue
        files.append(ImportFile(info, path, "/".join([ATTACHMENTS, *parts]), stored))
    return files


class Unreadable(Exception):
    """The archive's entry could not be read (never the store's or the spool's failure)."""


async def entry_chunks(zipped: zipfile.ZipFile, info: zipfile.ZipInfo) -> AsyncIterator[bytes]:
    handle = await _reading(zipped.open, info)
    try:
        while chunk := await _reading(handle.read, 64 * 1024):
            yield chunk
    finally:
        handle.close()


async def _reading[**P, T](read: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> T:
    try:
        return await asyncio.to_thread(read, *args, **kwargs)
    except archive.UNREADABLE as error:
        raise Unreadable from error
