"""SQL of the installation's setup row (`installation_setup`, one row, id 1)."""

import secrets
from datetime import datetime

from sqlalchemy import select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.setup.models import NONCE_BYTES, ROW_ID, InstallationSetup


class SetupRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def present(self, table: str = "installation_setup") -> bool:
        """Whether the table exists: a process may start before its migration ran
        (reviews SB-4, SU-1; `app_user` too on a database never migrated)."""
        found = await self.session.scalar(text("SELECT to_regclass(:name)"), {"name": table})
        return found is not None

    async def row(self) -> InstallationSetup | None:
        """The row as stored now (read anew, never from the session's identity map)."""
        stmt = (
            select(InstallationSetup)
            .where(InstallationSetup.id == ROW_ID)
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(stmt)

    async def ensure_row(self) -> InstallationSetup:
        """The row, made with a fresh nonce if missing (a database emptied by tests or
        restored from a dump of one; the migration makes it everywhere else)."""
        await self.session.execute(
            insert(InstallationSetup)
            .values(id=ROW_ID, nonce=secrets.token_bytes(NONCE_BYTES), completed_at=None)
            .on_conflict_do_nothing(index_elements=[InstallationSetup.id])
        )
        row = await self.row()
        assert row is not None
        return row

    async def complete(self, now: datetime) -> None:
        """Close the wizard for good: `completed_at` set once, never moved or cleared."""
        await self.ensure_row()
        await self.session.execute(
            update(InstallationSetup)
            .where(InstallationSetup.id == ROW_ID, InstallationSetup.completed_at.is_(None))
            .values(completed_at=now)
        )
