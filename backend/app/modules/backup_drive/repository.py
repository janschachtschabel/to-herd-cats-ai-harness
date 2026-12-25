"""The SQL of `backup_drive`: one row per organisation. What the worker writes
(`mine`) names the connection and the lease it began with, never the row's version: an
owner's change of how many copies to keep does not stop a copy, a disconnect does."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import ColumnElement, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.repository import advisory_xact_lock
from app.modules.backup_drive.models import BackupDrive, DriveState


class BackupDriveRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def lock_first(self, org_id: uuid.UUID) -> None:
        """Two owners connecting at once: one row, one connector."""
        await advisory_xact_lock(self.session, f"backup-drive:{org_id}")

    async def get(self, org_id: uuid.UUID, *, lock: bool = False) -> BackupDrive | None:
        stmt = select(BackupDrive).where(BackupDrive.org_id == org_id)
        if lock:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        return await self.session.scalar(stmt)

    async def add(self, drive: BackupDrive) -> BackupDrive:
        self.session.add(drive)
        await self.session.flush()
        return drive

    async def claimed(self, drive_id: uuid.UUID) -> BackupDrive | None:
        stmt = select(BackupDrive).where(BackupDrive.id == drive_id)
        return await self.session.scalar(stmt.execution_options(populate_existing=True))

    async def mine(
        self, drive_id: uuid.UUID, connector_id: uuid.UUID, lease: datetime, **values: Any
    ) -> bool:
        """The worker's write; False (nothing written) once the lease is another's or
        the connection changed or was let go."""
        stmt = (
            update(BackupDrive)
            .where(
                BackupDrive.id == drive_id,
                BackupDrive.connector_id == connector_id,
                BackupDrive.leased_until == lease,
                BackupDrive.state == DriveState.ACTIVE,
            )
            .values(**values)
            .returning(BackupDrive.id)
            .execution_options(synchronize_session=False)
        )
        return await self.session.scalar(stmt) is not None

    async def standing(self) -> tuple[datetime | None, int]:
        """For the gauges: the oldest last copy of the connected ones, and how many
        fail (five times in a row, or without access)."""
        connected = BackupDrive.connector_id.is_not(None)
        row = (
            await self.session.execute(
                select(
                    func.min(BackupDrive.copied_at).filter(connected),
                    func.count().filter(connected & failing_sql()),
                )
            )
        ).one()
        return row[0], row[1]


# So many failed copies in a row tell the owners and count as failing.
TELL_AT = 5


def failing_sql() -> ColumnElement[bool]:
    """Connected once (`copied_at` or a code) and no longer getting through."""
    refused = (BackupDrive.state == DriveState.NEEDS_RECONNECT) & BackupDrive.last_code.is_not(None)
    return refused | (BackupDrive.failures >= TELL_AT)


async def all_drives(session: AsyncSession) -> list[BackupDrive]:
    """Every row, locked: for the operator's key rotation (`scripts/rotate_secrets.py`)."""
    stmt = select(BackupDrive).order_by(BackupDrive.id).with_for_update()
    return list((await session.scalars(stmt)).all())
