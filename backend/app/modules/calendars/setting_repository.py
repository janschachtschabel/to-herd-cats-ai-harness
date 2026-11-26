"""SQL for the organisation's calendar switches (`calendar_setting`, one row per
organisation, missing means off)."""

import uuid
from dataclasses import dataclass

from sqlalchemy import false, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.calendars.models import CalendarSetting
from app.modules.users.models import User


@dataclass(frozen=True, slots=True)
class CalendarStanding:
    """What decides a person's `calendar.sync` and `calendar.feed` (`standing.py`):
    her activity and role and the organisation's two switches."""

    is_active: bool
    system_role: SystemRole
    sync_enabled: bool
    feeds_enabled: bool


class CalendarSettingRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def get(self) -> CalendarSetting | None:
        stmt = select(CalendarSetting).where(CalendarSetting.org_id == self.org_id)
        return await self.session.scalar(stmt)

    async def standing(self, user_id: uuid.UUID) -> CalendarStanding | None:
        """The person's activity and role and the switches, in one statement (None: no
        such person here)."""
        stmt = (
            select(
                User.is_active,
                User.system_role,
                func.coalesce(CalendarSetting.sync_enabled, false()),
                func.coalesce(CalendarSetting.feeds_enabled, false()),
            )
            .outerjoin(CalendarSetting, CalendarSetting.org_id == User.org_id)
            .where(User.org_id == self.org_id, User.id == user_id)
        )
        row = (await self.session.execute(stmt)).one_or_none()
        if row is None:
            return None
        return CalendarStanding(bool(row[0]), SystemRole(row[1]), bool(row[2]), bool(row[3]))

    async def standing_held(self, user_id: uuid.UUID) -> CalendarStanding | None:
        """`standing` read with the person's row and the switches' row locked FOR SHARE
        until the transaction ends: a deactivation or a switch turned off that committed
        meanwhile is seen, and neither commits before this transaction ends (a new
        feed, `feeds.create`). Two statements: FOR SHARE refuses the nullable side of an
        outer join."""
        person = (
            await self.session.execute(
                select(User.is_active, User.system_role)
                .where(User.org_id == self.org_id, User.id == user_id)
                .with_for_update(read=True)
            )
        ).one_or_none()
        if person is None:
            return None
        switches = (
            await self.session.execute(
                select(CalendarSetting.sync_enabled, CalendarSetting.feeds_enabled)
                .where(CalendarSetting.org_id == self.org_id)
                .with_for_update(read=True)
            )
        ).one_or_none()
        sync, feeds = (bool(switches[0]), bool(switches[1])) if switches else (False, False)
        return CalendarStanding(bool(person[0]), SystemRole(person[1]), sync, feeds)

    async def lock(self) -> CalendarSetting:
        """The row, created at version 1 if missing, locked until the transaction ends."""
        await self.session.execute(
            insert(CalendarSetting)
            .values(org_id=self.org_id, version=1)
            .on_conflict_do_nothing(index_elements=["org_id"])
        )
        stmt = (
            select(CalendarSetting)
            .where(CalendarSetting.org_id == self.org_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.session.scalars(stmt)).one()
