"""Who holds `drive.connect`, `mail.connect` (plan M11 decision 4) and
`obsidian.connect`: every active person of the organisation but guests, while the
organisation's switch for it is on. Derived, never stored on the
person; the permission check (`core/access.py`) asks
`holds_connect`, and a path that connects asks `may_connect` on what
`IntegrationSettingRepository.standing_held` read with the switch held FOR SHARE."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.integrations.models import Switch
from app.modules.integrations.repository import IntegrationSettingRepository, IntegrationStanding

__all__ = ["Switch", "holds_connect", "may_connect"]


def may_connect(standing: IntegrationStanding) -> bool:
    return standing.enabled and standing.is_active and standing.system_role != SystemRole.GUEST


async def holds_connect(
    session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID, switch: Switch
) -> bool:
    found = await IntegrationSettingRepository(session, org_id).standing(user_id, switch)
    return found is not None and may_connect(found)
