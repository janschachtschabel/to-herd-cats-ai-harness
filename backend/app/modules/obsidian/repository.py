"""SQL for connected vaults. Everything is scoped by the organisation except `lookup`,
which finds a key before anyone's organisation is known; what it finds carries it."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ColumnElement, and_, false, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor, member_space_ids
from app.core.principal import SystemRole
from app.modules.audit.models import AuditLog
from app.modules.integrations.models import IntegrationSetting
from app.modules.integrations.repository import IntegrationStanding
from app.modules.obsidian.models import ObsidianConnection
from app.modules.spaces.models import Space
from app.modules.users.models import User

RESTORED = "backup.restored"  # written by `ops/restore_after.py`


@dataclass(frozen=True, slots=True)
class Looked:
    """A connection with what decides whether its key counts now, from one statement."""

    connection: ObsidianConnection
    standing: IntegrationStanding


class ConnectionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def lookup(self, digest: bytes) -> Looked | None:
        connection = ObsidianConnection
        stmt = (
            select(
                connection,
                User.is_active,
                User.system_role,
                func.coalesce(IntegrationSetting.obsidian_enabled, false()),
            )
            .join(User, and_(User.id == connection.user_id, User.org_id == connection.org_id))
            .outerjoin(IntegrationSetting, IntegrationSetting.org_id == connection.org_id)
            .where(connection.token_hash == digest)
        )
        row = (await self.session.execute(stmt)).one_or_none()
        if row is None:
            return None
        standing = IntegrationStanding(bool(row[1]), SystemRole(row[2]), bool(row[3]))
        return Looked(row[0], standing)

    async def last_restore(self, org_id: uuid.UUID) -> uuid.UUID | None:
        """The newest entry of a backup put back: versions read before it say nothing."""
        entry = AuditLog
        stmt = select(entry.id).where(entry.org_id == org_id, entry.action == RESTORED)
        stmt = stmt.order_by(entry.created_at.desc(), entry.id.desc()).limit(1)
        found: uuid.UUID | None = await self.session.scalar(stmt)
        return found

    async def touch(self, org_id: uuid.UUID, id_: uuid.UUID, minute: datetime) -> None:
        """`last_used_at` to `minute`, unless it is there already (or later)."""
        last = ObsidianConnection.last_used_at
        await self.session.execute(
            update(ObsidianConnection)
            .where(
                ObsidianConnection.org_id == org_id,
                ObsidianConnection.id == id_,
                or_(last.is_(None), last < minute),
            )
            .values(last_used_at=minute)
        )

    async def space(self, actor: Actor, space_id: uuid.UUID) -> Space | None:
        """The space if the actor belongs to it, never what admin power opens."""
        stmt = select(Space).where(
            Space.org_id == actor.org_id,
            Space.id == space_id,
            Space.id.in_(member_space_ids(actor)),
        )
        return await self.session.scalar(stmt)

    async def add(self, connection: ObsidianConnection) -> ObsidianConnection:
        self.session.add(connection)
        await self.session.flush()
        return connection

    async def count_live(self, org_id: uuid.UUID, user_id: uuid.UUID) -> int:
        stmt = select(func.count()).where(
            ObsidianConnection.org_id == org_id,
            ObsidianConnection.user_id == user_id,
            ObsidianConnection.revoked_at.is_(None),
        )
        return int(await self.session.scalar(stmt) or 0)

    async def own(
        self, org_id: uuid.UUID, user_id: uuid.UUID, id_: uuid.UUID
    ) -> ObsidianConnection | None:
        stmt = select(ObsidianConnection).where(
            ObsidianConnection.org_id == org_id,
            ObsidianConnection.user_id == user_id,
            ObsidianConnection.id == id_,
        )
        return await self.session.scalar(stmt)

    async def own_page(
        self, org_id: uuid.UUID, user_id: uuid.UUID, before: uuid.UUID | None, limit: int
    ) -> list[tuple[ObsidianConnection, str]]:
        """The person's connections with their space's name, ended ones too, newest first."""
        stmt = (
            select(ObsidianConnection, Space.name)
            .join(Space, Space.id == ObsidianConnection.space_id)
            .where(ObsidianConnection.org_id == org_id, ObsidianConnection.user_id == user_id)
        )
        if before is not None:
            stmt = stmt.where(ObsidianConnection.id < before)
        stmt = stmt.order_by(ObsidianConnection.id.desc()).limit(limit)
        return [(row[0], row[1]) for row in (await self.session.execute(stmt)).all()]

    async def revoke(self, org_id: uuid.UUID, id_: uuid.UUID, now: datetime) -> bool:
        """Whether this call ended it."""
        return bool(await self._revoke(org_id, now, ObsidianConnection.id == id_))

    async def revoke_of_user(
        self, org_id: uuid.UUID, user_id: uuid.UUID, now: datetime
    ) -> list[uuid.UUID]:
        return await self._revoke(org_id, now, ObsidianConnection.user_id == user_id)

    async def revoke_all(self, org_id: uuid.UUID, now: datetime) -> int:
        return len(await self._revoke(org_id, now))

    async def _revoke(
        self, org_id: uuid.UUID, now: datetime, *where: ColumnElement[bool]
    ) -> list[uuid.UUID]:
        """Ends the live connections matching `where`, locked in id order first: two such
        calls never each hold a row the other waits for."""
        locked = (
            select(ObsidianConnection.id)
            .where(
                ObsidianConnection.org_id == org_id,
                ObsidianConnection.revoked_at.is_(None),
                *where,
            )
            .order_by(ObsidianConnection.id)
            .with_for_update()
        )
        ids = list((await self.session.scalars(locked)).all())
        if ids:
            await self.session.execute(
                update(ObsidianConnection)
                .where(ObsidianConnection.org_id == org_id, ObsidianConnection.id.in_(ids))
                .values(revoked_at=now)
            )
        return ids
