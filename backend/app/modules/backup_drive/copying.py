"""Copying the newest backup to Google Drive and clearing old copies there.

- What: the newest good archive of the backup directory made after the last one copied
  (`newest`); archives in between are not made up for. Uploaded ones (`upload-…`) never.
- `copy`: a copy of it this installation made already, under our key, counts. Else it is
  sealed and sent piece by piece (`pieces.PIECE`); after a failure Google is asked how
  much arrived and the upload goes on from there. Google's checksum of what it stored
  must be ours: only then is the upload marked as a copy (`client.keep`). One that never
  got so far is no copy and goes before the next upload.
- `clear`, only after a copy was recorded: of the copies this installation made under
  its key the newest `keep` stay; another's (a restored one is another too,
  `restored.py`), and the one just made, are never touched. One dated ahead (`AHEAD`)
  stays too, until its day, and takes no place of the `keep`.
"""

import asyncio
import hashlib
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import case

from app.core.google_transport import GoogleError, Unavailable
from app.modules.backup_drive.client import Progress, SessionGone
from app.modules.backup_drive.models import BackupDrive, Doing
from app.modules.backup_drive.pieces import PIECE, Patience
from app.modules.backup_drive.remote import SENDING, Copy
from app.modules.backup_drive.working import LOOK_EVERY, Failed, Work
from app.ops import sealing
from app.ops.retention import ArchiveInfo, list_archives

# The way to Google works again: a fetch that failed on it is over. What was wrong with the
# copy itself, or with the disk here, is said until somebody fetches again.
_STILL_SAID = case(
    (BackupDrive.fetch_code.startswith("google."), None), else_=BackupDrive.fetch_code
)


@dataclass(frozen=True, slots=True)
class Plan:
    """What the row said when the round began."""

    archive: ArchiveInfo
    folder_id: str | None
    key: bytes
    source_id: str


# An archive dated later than this from now was made while the clock ran ahead: it must
# not pass for the newest until that day comes.
AHEAD = timedelta(hours=1)


def newest(directory: Path, now: datetime) -> ArchiveInfo | None:
    good = [a for a in list_archives(directory) if a.ok and a.created_at <= now + AHEAD]
    return max(good, key=lambda archive: (archive.created_at, archive.name), default=None)


async def copy(work: Work, directory: Path, plan: Plan) -> str:
    """The copy made and recorded; its id."""
    path, own = directory / plan.archive.name, sealing.key_id(plan.key).hex()
    plain = (await asyncio.to_thread(path.stat)).st_size
    size = sealing.sealed_size(plain)
    await work.begin(Doing.COPY, size)
    wanted = (plan.archive.name, own, plan.source_id, size)
    made = next(
        (
            copy
            for copy in await work.client.copies()
            if (copy.archive, copy.key_id, copy.source_id, copy.size) == wanted
        ),
        None,
    )
    if made is None:
        await _tidy(work, plan.source_id)
        folder_id = await work.client.folder(plan.folder_id)
        await work.write(folder_id=folder_id)
        with await asyncio.to_thread(path.open, "rb") as source:
            sealed = sealing.Sealed(source, plain, plan.key)
            made = await _send(work, folder_id, plan, own, sealed)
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
        fetch_code=_STILL_SAID,
        next_at=now + LOOK_EVERY,
    )
    return made.id


async def _tidy(work: Work, source_id: str) -> None:
    """Uploads of ours that arrived and were never found good."""
    for left in await work.client.copies(SENDING):
        if left.source_id == source_id:
            await work.client.delete(left.id)


async def _send(
    work: Work, folder_id: str, plan: Plan, key_id: str, sealed: sealing.Sealed
) -> Copy:
    session = await work.client.begin(
        folder_id,
        plan.archive.name,
        plan.archive.created_at,
        (key_id, plan.source_id),
        sealed.size,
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
    if made.size != size or made.sha256 not in (None, digest):
        with suppress(GoogleError):  # `_tidy` tries again
            await work.client.delete(made.id)
        raise Failed("backup_drive.checksum")
    patience = Patience()
    while True:
        await work.step(size)
        try:
            await work.client.keep(made.id)
            return made
        except GoogleError as failure:
            await patience.after(failure)


async def clear(work: Work, made_id: str, own: tuple[str, str], keep: int) -> None:
    """`own`: our key's id and the installation's."""
    latest = work.clock.now() + AHEAD
    ours = [
        copy
        for copy in await work.client.copies()
        if (copy.key_id, copy.source_id) == own and copy.made_at <= latest
    ]
    for copy in ours[keep:]:
        if copy.id != made_id:
            await work.step(0)
            await work.client.delete(copy.id)
