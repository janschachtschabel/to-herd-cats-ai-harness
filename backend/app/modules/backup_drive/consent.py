"""The end of the consent at Google (`oauth/purpose_hooks.after_store`), in the
transaction that stores the tokens."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.backup_drive.models import DriveState
from app.modules.backup_drive.repository import BackupDriveRepository
from app.modules.backups.live import tell_managers


async def connected(
    session: AsyncSession, org_id: uuid.UUID, connector_id: uuid.UUID, now: datetime
) -> None:
    """The newest backup is copied at once. It may be another account than before: what
    lies there is looked at anew (`archive_at` forgotten), and a copy still running
    against the old access ends (`leased_until`)."""
    drive = await BackupDriveRepository(session).get(org_id, lock=True)
    if drive is None or drive.connector_id != connector_id:
        return
    drive.state = DriveState.ACTIVE
    drive.last_code = None
    drive.failures = 0
    drive.archive_at = None
    drive.doing = None
    drive.leased_until = None
    drive.next_at = now
    drive.version += 1
    await session.flush()
    await tell_managers(session, org_id, None)
