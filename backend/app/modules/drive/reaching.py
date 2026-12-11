"""Reaching Google Drive through a connection (plan M11 task 4): `access_of` builds the
connection's `GoogleAccess` in the caller's short transaction (None without its
connector, or while it is not usable); `client` the Drive client for it, to be used
with no transaction open (I5). `BASE` and `ORIGINS` are where it asks (tests point them
at the Drive stub)."""

from dataclasses import replace

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.google_api import GOOGLE_ORIGINS, GoogleAccess, access_for
from app.modules.connectors.models import Purpose
from app.modules.connectors.repository import personal_of, space_of
from app.modules.drive.client import DRIVE_BASE, PAGE_SIZE, DriveClient
from app.modules.drive.models import AccountState, DriveAccount

BASE = DRIVE_BASE
ORIGINS: tuple[str, ...] = GOOGLE_ORIGINS


async def access_of(session: AsyncSession, account: DriveAccount) -> GoogleAccess | None:
    if account.connector_id is None or account.shown_state != AccountState.ACTIVE:
        return None
    if account.owner_id is not None:
        repo = personal_of(session, account.org_id, account.owner_id, Purpose.DRIVE)
    else:
        assert account.space_id is not None
        repo = space_of(session, account.org_id, account.space_id, Purpose.DRIVE)
    connector = await repo.get(account.connector_id)
    if connector is None:
        return None
    return replace(await access_for(session, connector, Purpose.DRIVE), origins=ORIGINS)


def client(access: GoogleAccess, *, page_size: int = PAGE_SIZE) -> DriveClient:
    return DriveClient(access, base=BASE, page_size=page_size)
