"""Google's access for one step of the copies: plain values out of a short transaction
(`core/google_api.GoogleAccess`), so none is open while Google answers."""

from dataclasses import replace

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.core.google_api import GoogleAccess, access_for
from app.modules.backup_drive import client
from app.modules.backup_drive.models import BackupDrive
from app.modules.connectors.models import Purpose
from app.modules.connectors.repository import shared_of


class GoogleFailed(AppError):
    """Google refused or failed (its code, never its words)."""

    status_code = 502
    code = "google.unavailable"


async def access_of(session: AsyncSession, drive: BackupDrive) -> GoogleAccess | None:
    """None without a connection; a credential that cannot be read raises
    `core/google_transport.GoogleError`."""
    if drive.connector_id is None:
        return None
    connector = await shared_of(session, drive.org_id, Purpose.BACKUP).get(drive.connector_id)
    if connector is None:
        return None
    return replace(await access_for(session, connector, Purpose.BACKUP), origins=client.ORIGINS)
