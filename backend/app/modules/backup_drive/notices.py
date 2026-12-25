"""Telling the owners that their backups no longer reach Google Drive: one notification
`backup_drive` each (about the person's own account, as the second factor's lock), only
when it begins: the access refused, or the fifth copy in a row failed."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.backup_drive.models import DriveState
from app.modules.backup_drive.repository import BackupDriveRepository
from app.modules.backups.live import tell_managers
from app.modules.backups.repository import BackupRunRepository
from app.modules.messaging.notification_models import NotificationReason
from app.modules.messaging.notification_repository import NotificationRepository


async def tell(session: AsyncSession, org_id: uuid.UUID) -> None:
    notifications = NotificationRepository(session, org_id)
    for user_id in await BackupRunRepository(session).managers(org_id):
        await notifications.renew_about_account(user_id, user_id, NotificationReason.BACKUP_DRIVE)


async def refused(
    session: AsyncSession,
    org_id: uuid.UUID,
    connector_id: uuid.UUID | None,
    code: str,
    version: int,
) -> None:
    """The access no longer works: nothing more is tried until an owner connects again.
    `version`: the row's when the access was read; a consent since then (or any other
    change, then the next request says it again) leaves the row as it is."""
    drive = await BackupDriveRepository(session).get(org_id, lock=True)
    if drive is None or (drive.connector_id, drive.version) != (connector_id, version):
        return
    if drive.state != DriveState.ACTIVE:
        return
    drive.state = DriveState.NEEDS_RECONNECT
    drive.last_code = code
    drive.doing = drive.leased_until = None
    if drive.fetch_id is not None:
        drive.fetch_id = drive.fetch_name = drive.fetch_key_ref = None
        drive.fetch_code = code
    drive.version += 1
    await session.flush()
    await tell(session, org_id)
    await tell_managers(session, org_id, None)
