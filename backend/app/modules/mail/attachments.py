"""Downloading one attachment of a mail (plan M11 decision 13, task 12): only ever as a
download, never shown, never stored, never given to a model.

- The mail as its view read it decides (`inbox.InboxService.attachment`): one read
  whole within `HERD_MAIL_TEXT_FETCH_BYTES` is cut from those bytes (`writing`); of
  one read only in part, an attachment the view did not list is 404
  `mail.attachment_not_found` (`require_listed`, review M11 R12-3).
- Else the whole mail (at most `HERD_MAIL_MAX_BYTES`; beyond, 422 `mail.too_large` before
  it is asked for) is written by the provider straight into a new file under
  `HERD_DATA_DIR/tmp` (`core/spool.spool_dir`, 0600): never held whole in memory.
- The reader's child (`mime_bounded.attachment_bounded`) decodes the attachment from
  that file into a second new file; an index the mail does not have is 404
  `mail.attachment_not_found`, a mail it gives up on 422 `mail.too_costly`.
- The attachment is scanned (`core/virus_scan`: a find 422
  `attachment.rejected_by_scan`, no scanner reached 503 `attachment.scan_unavailable`)
  with no transaction open, then streamed as `application/octet-stream`; the router
  adds `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff` and
  `Cache-Control: no-store`.
- Both files are unlinked as soon as the second is open (a file a crash leaves behind
  is removed at start, `spool.remove_stale_spools`); the open one is closed when the
  answer ends."""

import asyncio
import os
import secrets
import tempfile
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from typing import IO

from app.core import virus_scan
from app.core.config import Settings
from app.core.spool import spool_dir
from app.modules.mail import metrics
from app.modules.mail.mime.parts import AttachmentInfo
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.mime_bounded import (
    AttachmentMissing,
    MailBusy,
    MailTooCostly,
    attachment_bounded,
)

CHUNK = 64 * 1024


@dataclass
class Download:
    """An attachment ready to stream: its open file (from the start), name and size;
    `release` once its stream ended (the person's open download, `gate.download`)."""

    file: IO[bytes]
    filename: str
    size: int
    release: Callable[[], None] = lambda: None


def writing(raw: bytes) -> Callable[[IO[bytes]], Awaitable[int]]:
    """A `fetch_into` for a mail already fetched whole (within the text budget)."""

    async def into(file: IO[bytes]) -> int:
        return await asyncio.to_thread(file.write, raw)

    return into


def require_listed(mail: ReadMail, index: int) -> None:
    """A mail read only in part offers only the attachments its view listed (review M11
    R12-3): any other index is 404 `mail.attachment_not_found`, before the whole mail
    is fetched."""
    if all(found.index != index for found in mail.attachments):
        metrics.parsed("attachment_missing")
        raise AttachmentMissing()


async def _chunks(file: IO[bytes]) -> AsyncIterator[bytes]:
    await asyncio.to_thread(file.seek, 0)
    while chunk := await asyncio.to_thread(file.read, CHUNK):
        yield chunk


def _unlink(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        pass


async def download(
    fetch_into: Callable[[IO[bytes]], Awaitable[int]], index: int, settings: Settings
) -> Download:
    """`fetch_into(file)` writes the whole mail into `file` (the provider's `fetch_to`
    through the caller's gate and backoff); then the attachment `index` is cut out,
    scanned and handed back open."""
    directory = spool_dir()
    directory.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=directory, prefix="mail-")
    raw_path = Path(name)
    out_path = directory / f"mail-part-{secrets.token_hex(16)}"
    opened: IO[bytes] | None = None
    try:
        with os.fdopen(handle, "w+b") as raw:
            await fetch_into(raw)
        info = await _cut(raw_path, index, out_path, settings)
        opened = await asyncio.to_thread(out_path.open, "rb")
        _unlink(out_path)
        _unlink(raw_path)
        await virus_scan.scan(settings, _chunks(opened))
        await asyncio.to_thread(opened.seek, 0)
    except BaseException:
        if opened is not None:
            opened.close()
        _unlink(out_path)
        _unlink(raw_path)
        raise
    return Download(opened, info.filename or "attachment", info.size)


async def _cut(raw_path: Path, index: int, out_path: Path, settings: Settings) -> AttachmentInfo:
    try:
        info = await attachment_bounded(raw_path, index, out_path, settings)
    except AttachmentMissing:
        metrics.parsed("attachment_missing")
        raise
    except MailTooCostly:
        metrics.parsed("too_costly")
        raise
    except MailBusy:
        metrics.parsed("busy")
        raise
    metrics.parsed("attachment")
    return info
