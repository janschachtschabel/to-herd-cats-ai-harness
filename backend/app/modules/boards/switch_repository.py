"""SQL of the organisation's whiteboard switch (one row per organisation, missing: on)."""

import uuid

from sqlalchemy import ColumnElement, func, select, true
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.boards.models import BoardSetting
from app.modules.users.models import User


def switched_on(org_id: uuid.UUID) -> ColumnElement[bool]:
    stmt = select(BoardSetting.enabled).where(BoardSetting.org_id == org_id)
    return func.coalesce(stmt.scalar_subquery(), true())


class BoardSwitchRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def get(self) -> BoardSetting | None:
        stmt = select(BoardSetting).where(BoardSetting.org_id == self.org_id)
        return await self.session.scalar(stmt)

    async def is_on(self) -> bool:
        return bool(await self.session.scalar(select(switched_on(self.org_id))))

    async def is_on_for(self, user_id: uuid.UUID) -> bool:
        """Whether an active person of the organisation meets the switch on."""
        stmt = (
            select(func.coalesce(BoardSetting.enabled, true()))
            .select_from(User)
            .outerjoin(BoardSetting, BoardSetting.org_id == User.org_id)
            .where(User.org_id == self.org_id, User.id == user_id, User.is_active.is_(True))
        )
        return bool(await self.session.scalar(stmt))

    async def lock(self) -> BoardSetting:
        """The row, made (on, version 1) if missing, locked until the transaction ends."""
        await self.session.execute(
            insert(BoardSetting)
            .values(org_id=self.org_id, enabled=True, version=1)
            .on_conflict_do_nothing(index_elements=["org_id"])
        )
        stmt = (
            select(BoardSetting)
            .where(BoardSetting.org_id == self.org_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.session.scalars(stmt)).one()
