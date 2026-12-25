"""The copies in Google Drive after a restore (`ops/restore_after.finish_restore`). The
restored row comes with a working access: the state of a server that may still run
beside this one, a rehearsal for instance.

- Another installation than the one restored into (or an empty one) becomes one of its
  own: a new `source_id`, so it never clears the other's copies, and no copy at all
  until an owner connects (`backup_drive.restored`; she is told).
- The same installation taken back to an earlier state goes on; where that state is one
  without a working connection (from before Google was connected, or while it was not or
  waited for a consent), the copying has ended, and the owners are told.

What the worker was at when the archive was made is over in both."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.backup_drive import notices
from app.modules.backup_drive.models import DriveState, new_source
from app.modules.backup_drive.repository import BackupDriveRepository

RESTORED = "backup_drive.restored"


@dataclass(frozen=True, slots=True)
class Running:
    """The copies of the installation restored into, as they stood before."""

    source_id: str
    active: bool


async def settle(session: AsyncSession, org_id: uuid.UUID, running: Running | None) -> None:
    """`running`: None where nothing ran, or no copies were set up."""
    drive = await BackupDriveRepository(session).get(org_id, lock=True)
    ended = drive is None or drive.connector_id is None or drive.state != DriveState.ACTIVE
    if running is not None and running.active and ended:
        await notices.tell(session, org_id)
    if drive is None:
        return
    drive.doing = drive.leased_until = drive.fetch_code = None
    drive.fetch_id = drive.fetch_name = drive.fetch_key_ref = None
    if running is None or drive.source_id != running.source_id:
        drive.source_id = new_source()
        if drive.connector_id is not None:
            drive.state = DriveState.NEEDS_RECONNECT
            drive.last_code = RESTORED
            await notices.tell(session, org_id)
    drive.version += 1
    await session.flush()
