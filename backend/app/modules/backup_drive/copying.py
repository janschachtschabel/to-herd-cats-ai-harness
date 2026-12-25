"""Copying the newest backup to Google Drive and clearing old copies there.

- What: the newest good archive of the backup directory made after the last one copied
  (`newest`); archives in between are not made up for. Uploaded ones (`upload-…`) never.
- `copy`: a copy of it that lies there whole already, under our key, counts. Else it is
  sealed and sent piece by piece (`pieces.PIECE`); after a failure Google is asked how
  much arrived and the upload goes on from there. Google's checksum of what it stored
  must be ours, else the copy is deleted again.
- `clear`, only after a copy was recorded: of the copies under our own key the newest
  `keep` stay; another installation's, and the one just made, are never touched.
"""

import asyncio
import hashlib
from dataclasses import dataclass
from pathlib import Path

from app.core.google_transport import GoogleError, Unavailable
from app.modules.backup_drive.client import Copy, Progress, SessionGone
from app.modules.backup_drive.models import Doing
from app.modules.backup_drive.pieces import PIECE, Patience
from app.modules.backup_drive.working import LOOK_EVERY, Failed, Work
from app.ops import sealing
from app.ops.retention import ArchiveInfo, list_archives


@dataclass(frozen=True, slots=True)
class Plan:
    """What the row said when the round began."""

    archive: ArchiveInfo
    folder_id: str | None
    key: bytes


def newest(directory: Path) -> ArchiveInfo | None:
    good = [archive for archive in list_archives(directory) if archive.ok]
    return max(good, key=lambda archive: (archive.created_at, archive.name), default=None)


async def copy(work: Work, directory: Path, plan: Plan) -> tuple[str, str]:
    """The copy made and recorded; its folder's id and its own."""
    path, own = directory / plan.archive.name, sealing.key_id(plan.key).hex()
    plain = (await asyncio.to_thread(path.stat)).st_size
    size = sealing.sealed_size(plain)
    await work.begin(Doing.COPY, size)
    folder_id = await work.client.folder(plan.folder_id)
    await work.write(folder_id=folder_id)
    made = next(
        (
            copy
            for copy in await work.client.copies(folder_id)
            if (copy.archive, copy.key_id, copy.size) == (plan.archive.name, own, size)
        ),
        None,
    )
    if made is None:
        with await asyncio.to_thread(path.open, "rb") as source:
            sealed = sealing.Sealed(source, plain, plan.key)
            made = await _send(work, folder_id, plan.archive, own, sealed)
    now = work.clock.now()
    await work.write(
        tell=True,
        doing=None,
        archive=plan.archive.name,
        archive_at=plan.archive.created_at,
        copied_at=now,
        copied_bytes=made.size,
        failures=0,
        last_code=None,
        next_at=now + LOOK_EVERY,
    )
    return folder_id, made.id


async def _send(
    work: Work, folder_id: str, archive: ArchiveInfo, key_id: str, sealed: sealing.Sealed
) -> Copy:
    session = await work.client.begin(
        folder_id, archive.name, archive.created_at, key_id, sealed.size
    )
    digest, offset, patience = hashlib.sha256(), 0, Patience()
    piece, unsure = b"", False
    while True:
        await work.step(offset)
        if not unsure:
            piece = await asyncio.to_thread(sealed.read_at, offset, PIECE)
        try:
            if unsure:
                progress = await work.client.standing(session)
            else:
                progress = await work.client.put(session, offset, piece)
        except SessionGone:
            raise Failed("backup_drive.upload_lost") from None
        except GoogleError as failure:
            await patience.after(failure)
            unsure = True
            continue
        arrived = _arrived(progress, offset, len(piece))
        await asyncio.to_thread(digest.update, piece[:arrived])
        offset += arrived
        if progress.done is not None:
            return await _checked(work, progress.done, sealed.size, digest.hexdigest())
        if arrived:
            patience.moved()
        elif not unsure:  # taken, and yet nothing arrived
            await patience.after(Unavailable())
        unsure = False


def _arrived(progress: Progress, offset: int, sent: int) -> int:
    """How much of the piece at `offset` Google has; more or less than can be is no
    upload to go on with."""
    arrived = progress.received - offset
    if not 0 <= arrived <= sent:
        raise Failed("backup_drive.upload_lost")
    return arrived


async def _checked(work: Work, made: Copy, size: int, digest: str) -> Copy:
    """Google computes the checksum of what it stored; without one the size counts."""
    if made.size == size and made.sha256 in (None, digest):
        return made
    await work.client.delete(made.id)
    raise Failed("backup_drive.checksum")


async def clear(work: Work, folder_id: str, made_id: str, key_id: str, keep: int) -> None:
    ours = [copy for copy in await work.client.copies(folder_id) if copy.key_id == key_id]
    for copy in ours[keep:]:
        if copy.id != made_id:
            await work.step(0)
            await work.client.delete(copy.id)
