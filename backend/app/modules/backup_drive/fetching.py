"""A copy brought back from Google Drive: read in pieces, opened with its recovery key,
checked like every uploaded archive (`backups/archives.receive`) and then one of the
installation's archives. Nothing of a copy that does not open or check stays."""

import asyncio
import errno
import shutil
from collections.abc import AsyncIterator
from pathlib import Path

from app.core.google_transport import GoogleError
from app.modules.backup_drive.models import Doing
from app.modules.backup_drive.pieces import PIECE, Patience
from app.modules.backup_drive.remote import Copy
from app.modules.backup_drive.working import Failed, Work
from app.modules.backups.archives import ArchiveInvalid, UploadTooLarge, receive
from app.ops import sealing

# A piece with all its tries: `receive` waits for no longer.
READ_SECONDS = 3 * 60 * 60.0
WHOLE_SECONDS = 7 * 24 * 60 * 60.0  # the lease, not a clock, ends one that hangs
SPARE_BYTES = 64 * 1024 * 1024
NO_SPACE = "backup_drive.no_space"
INVALID = "backup_drive.copy_invalid"


async def fetch(work: Work, directory: Path, file_id: str, key: bytes) -> Path:
    """The archive in its place."""
    copy = await work.client.copy(file_id)
    try:
        plain = sealing.plain_size(copy.size)
        free = (await asyncio.to_thread(shutil.disk_usage, directory)).free
        if free < plain + SPARE_BYTES:
            raise Failed(NO_SPACE)
        await work.begin(Doing.FETCH, copy.size)
        async with work.held():  # the check of a large archive outlasts a lease
            found = await receive(
                directory,
                _opened(work, copy, sealing.Opener(key)),
                max_bytes=plain,
                read_timeout=READ_SECONDS,
                whole_timeout=WHOLE_SECONDS,
                at=work.clock.now(),
            )
        return found.path
    except sealing.SealingError as failure:
        raise Failed(failure.code) from None
    except (ArchiveInvalid, UploadTooLarge):
        raise Failed(INVALID) from None
    except OSError as failure:
        full = failure.errno in (errno.ENOSPC, errno.EDQUOT)
        raise Failed(NO_SPACE if full else "backup_drive.disk") from None


async def _opened(work: Work, copy: Copy, opener: sealing.Opener) -> AsyncIterator[bytes]:
    patience, offset = Patience(), 0
    while offset < copy.size:
        await work.step(offset)
        end = min(offset + PIECE, copy.size)
        try:
            piece = await work.client.read(copy.id, offset, end)
        except GoogleError as failure:
            await patience.after(failure)
            continue
        patience.moved()
        offset = end
        yield await asyncio.to_thread(opener.feed, piece)
    yield await asyncio.to_thread(opener.finish)
