"""SQL of the whiteboards AI may read: not deleted, not locked for AI, in a space whose AI
policy admits it. Whose rights count is the caller's selection of spaces."""

import uuid
from collections.abc import Collection

from sqlalchemy import Select, false, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_space_ids
from app.modules.boards.models import Board
from app.modules.boards.switch_repository import switched_on
from app.modules.spaces.models import Space


class BoardReadingRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def page(
        self,
        spaces: Select[uuid.UUID],
        location: DataLocation,
        *,
        space_id: uuid.UUID | None,
        after: uuid.UUID | None,
        limit: int,
    ) -> list[tuple[Board, str]]:
        """Newest first, each with its space's name."""
        stmt = (
            select(Board, Space.name)
            .join(Space, Space.id == Board.space_id)
            .where(
                Board.org_id == self.org_id,
                Board.deleted_at.is_(None),
                Board.no_ai.is_(false()),
                Board.space_id.in_(spaces),
                Board.space_id.in_(ai_space_ids(self.org_id, location)),
            )
        )
        if space_id is not None:
            stmt = stmt.where(Board.space_id == space_id)
        if after is not None:
            stmt = stmt.where(Board.id < after)
        rows = await self.session.execute(stmt.order_by(Board.id.desc()).limit(limit))
        return [(board, name) for board, name in rows]

    async def find(self, board_id: uuid.UUID, spaces: Select[uuid.UUID]) -> Board | None:
        """In one statement, whatever hides it. The run's own check says whether its
        connection may receive the space (as for a page)."""
        stmt = select(Board).where(
            Board.org_id == self.org_id,
            Board.id == board_id,
            Board.deleted_at.is_(None),
            Board.no_ai.is_(false()),
            Board.space_id.in_(spaces),
            Board.space_id.in_(ai_space_ids(self.org_id)),
        )
        return await self.session.scalar(stmt)

    async def still_open(self, ids: Collection[uuid.UUID]) -> set[uuid.UUID]:
        """Which of these boards are there and not locked for AI; none while the switch is off."""
        stmt = select(Board.id).where(
            Board.org_id == self.org_id,
            Board.id.in_(sorted(ids)),
            Board.deleted_at.is_(None),
            Board.no_ai.is_(false()),
            switched_on(self.org_id),
        )
        return set(await self.session.scalars(stmt))
