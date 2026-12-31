"""Who holds `board.use`: every active person while the organisation's switch is on, guests
too (what a guest reads in a space, boards included, her membership there decides). Derived,
never stored on the person."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.boards.switch_repository import BoardSwitchRepository


async def holds_board_use(session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    return await BoardSwitchRepository(session, org_id).is_on_for(user_id)
