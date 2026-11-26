"""Who holds `calendar.sync` and `calendar.feed` (plan M10 decision 2): every active
person of the organisation but guests, while the organisation's switch for it is on
(sync, feeds). Derived, never stored on the person; the permission check
(`core/access.py`) asks these rules, and a feed's fetch asks `may_feed` on the row
its one lookup read (`feed_auth.py`)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.calendars.setting_repository import CalendarSettingRepository, CalendarStanding


def _person(is_active: bool, system_role: SystemRole) -> bool:
    return is_active and system_role != SystemRole.GUEST


def may_sync(standing: CalendarStanding) -> bool:
    return standing.sync_enabled and _person(standing.is_active, standing.system_role)


def may_feed(is_active: bool, system_role: SystemRole, feeds_enabled: bool) -> bool:
    return feeds_enabled and _person(is_active, system_role)


async def holds_calendar_sync(session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    found = await CalendarSettingRepository(session, org_id).standing(user_id)
    return found is not None and may_sync(found)


async def holds_calendar_feed(session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    found = await CalendarSettingRepository(session, org_id).standing(user_id)
    return found is not None and may_feed(found.is_active, found.system_role, found.feeds_enabled)
