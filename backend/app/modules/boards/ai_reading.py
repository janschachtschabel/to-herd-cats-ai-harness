"""Whiteboards for an AI member's tools: only those the actor may read, not locked for AI, in
a space open to AI; anything else, and every board while the switch is off, answers like an
unknown id."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, member_space_ids, require, visible_space_ids
from app.core.errors import NotFound
from app.modules.ai.models import DataLocation
from app.modules.boards.item_models import MAX_CONNECTIONS, MAX_ELEMENTS, BoardItem
from app.modules.boards.item_repository import BoardItemRepository
from app.modules.boards.models import Board
from app.modules.boards.reading_repository import BoardReadingRepository
from app.modules.boards.repository import BoardRepository
from app.modules.boards.service import board_not_found
from app.modules.boards.switch_repository import BoardSwitchRepository
from app.modules.boards.vote_repository import VoteRepository


@dataclass(frozen=True, slots=True)
class Listed:
    board: Board
    space_name: str
    elements: int


class BoardReader:
    def __init__(self, session: AsyncSession, actor: Actor) -> None:
        self.session, self.actor = session, actor
        self.boards = BoardReadingRepository(session, actor.org_id)

    async def _on(self) -> bool:
        return await BoardSwitchRepository(self.session, self.actor.org_id).is_on()

    async def listed(
        self,
        location: DataLocation,
        *,
        space_id: uuid.UUID | None,
        after: uuid.UUID | None,
        limit: int,
    ) -> list[Listed]:
        """Of one space, or of all the actor belongs to or that are open; an admin reaches
        another space by naming it (audited)."""
        if not await self._on():
            return []
        spaces = member_space_ids(self.actor)
        if space_id is not None:
            try:
                await require(self.session, self.actor, Action.BOARD_READ, space_id)
            except NotFound:
                return []
            spaces = visible_space_ids(self.actor)
        rows = await self.boards.page(spaces, location, space_id=space_id, after=after, limit=limit)
        repo = BoardRepository(self.session, self.actor.org_id)
        counts = await repo.elements([board.id for board, _ in rows])
        return [Listed(board, name, counts.get(board.id, 0)) for board, name in rows]

    async def board(self, board_id: uuid.UUID) -> Board:
        found = None
        if await self._on():
            found = await self.boards.find(board_id, visible_space_ids(self.actor))
        if found is None:
            raise board_not_found()
        try:
            await require(self.session, self.actor, Action.BOARD_READ, found.space_id)
        except NotFound:
            raise board_not_found() from None
        return found

    async def items(self, board: Board) -> list[BoardItem]:
        repo = BoardItemRepository(self.session, self.actor.org_id, board.id)
        return await repo.after(0, MAX_ELEMENTS + MAX_CONNECTIONS, live=True)

    async def votes(self, items: list[BoardItem]) -> dict[uuid.UUID, dict[str, int]]:
        """How many voted what on each; never who."""
        repo = VoteRepository(self.session, self.actor.org_id)
        counted = await repo.counted([item.id for item in items], self.actor.principal.id)
        return {id_: {v.symbol.value: v.count for v in votes} for id_, votes in counted.items()}
