"""SQL for the organisation's integration switches (`integration_setting`, one row per
organisation, missing means off)."""

import uuid
from dataclasses import dataclass

from sqlalchemy import false, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.integrations.models import IntegrationSetting, Switch
from app.modules.users.models import User


@dataclass(frozen=True, slots=True)
class IntegrationStanding:
    """What decides a person's `drive.connect` or `mail.connect` (`standing.py`): her
    activity and role and the organisation's switch for it."""

    is_active: bool
    system_role: SystemRole
    enabled: bool


class IntegrationSettingRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def get(self) -> IntegrationSetting | None:
        stmt = select(IntegrationSetting).where(IntegrationSetting.org_id == self.org_id)
        return await self.session.scalar(stmt)

    async def standing(self, user_id: uuid.UUID, switch: Switch) -> IntegrationStanding | None:
        """The person's activity and role and the switch, in one statement (None: no
        such person here)."""
        enabled = getattr(IntegrationSetting, switch.column)
        stmt = (
            select(User.is_active, User.system_role, func.coalesce(enabled, false()))
            .outerjoin(IntegrationSetting, IntegrationSetting.org_id == User.org_id)
            .where(User.org_id == self.org_id, User.id == user_id)
        )
        row = (await self.session.execute(stmt)).one_or_none()
        if row is None:
            return None
        return IntegrationStanding(bool(row[0]), SystemRole(row[1]), bool(row[2]))

    async def standing_held(self, user_id: uuid.UUID, switch: Switch) -> IntegrationStanding | None:
        """`standing` read with the person's row and the switches' row locked FOR SHARE
        until the transaction ends (the first lock of M11's order): a deactivation or a
        switch turned off that committed meanwhile is seen, and neither commits before
        the connecting transaction ends. Two statements: FOR SHARE refuses the nullable
        side of an outer join."""
        person = (
            await self.session.execute(
                select(User.is_active, User.system_role)
                .where(User.org_id == self.org_id, User.id == user_id)
                .with_for_update(read=True)
            )
        ).one_or_none()
        if person is None:
            return None
        enabled = await self.session.scalar(
            select(getattr(IntegrationSetting, switch.column))
            .where(IntegrationSetting.org_id == self.org_id)
            .with_for_update(read=True)
        )
        return IntegrationStanding(bool(person[0]), SystemRole(person[1]), bool(enabled))

    async def held(self) -> IntegrationSetting:
        """The row, created at version 1 if missing, held FOR SHARE until the transaction
        ends (M11's first lock, review R3-1): a path that pauses or resumes Drive
        connections by the switch reads its committed value, and a change of the switch
        waits for it or went first. Creating it first makes a switch's row made
        meanwhile wait for, never pass, this read."""
        await self.session.execute(
            insert(IntegrationSetting)
            .values(org_id=self.org_id, version=1)
            .on_conflict_do_nothing(index_elements=["org_id"])
        )
        stmt = (
            select(IntegrationSetting)
            .where(IntegrationSetting.org_id == self.org_id)
            .with_for_update(read=True)
            .execution_options(populate_existing=True)
        )
        return (await self.session.scalars(stmt)).one()

    async def lock(self) -> IntegrationSetting:
        """The row, created at version 1 if missing, locked until the transaction ends."""
        await self.session.execute(
            insert(IntegrationSetting)
            .values(org_id=self.org_id, version=1)
            .on_conflict_do_nothing(index_elements=["org_id"])
        )
        stmt = (
            select(IntegrationSetting)
            .where(IntegrationSetting.org_id == self.org_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.session.scalars(stmt)).one()
