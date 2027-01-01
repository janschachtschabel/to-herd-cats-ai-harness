"""SQL of the votes on a board, scoped by the organisation."""

import uuid
from collections.abc import Collection

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.boards.item_models import BoardItem
from app.modules.boards.vote_models import BoardVote, Counted, VoteSymbol

_ORDER = {symbol: n for n, symbol in enumerate(VoteSymbol)}


class VoteRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def counted(
        self, item_ids: Collection[uuid.UUID], viewer: uuid.UUID
    ) -> dict[uuid.UUID, list[Counted]]:
        """How many voted what on each, in the order of the symbols."""
        if not item_ids:
            return {}
        stmt = (
            select(
                BoardVote.item_id,
                BoardVote.symbol,
                func.count(),
                func.bool_or(BoardVote.user_id == viewer),
            )
            .where(BoardVote.org_id == self.org_id, BoardVote.item_id.in_(item_ids))
            .group_by(BoardVote.item_id, BoardVote.symbol)
        )
        found: dict[uuid.UUID, list[Counted]] = {}
        for item_id, symbol, count, mine in await self.session.execute(stmt):
            found.setdefault(item_id, []).append(Counted(VoteSymbol(symbol), count, mine))
        for votes in found.values():
            votes.sort(key=lambda v: _ORDER[v.symbol])
        return found

    async def add(self, item_id: uuid.UUID, user_id: uuid.UUID, symbol: VoteSymbol) -> bool:
        """False: it was there already."""
        row = {"org_id": self.org_id, "item_id": item_id, "user_id": user_id, "symbol": symbol}
        stmt = insert(BoardVote).values(row).on_conflict_do_nothing().returning(BoardVote.item_id)
        return await self.session.scalar(stmt) is not None

    async def remove(self, item_id: uuid.UUID, user_id: uuid.UUID, symbol: VoteSymbol) -> bool:
        stmt = (
            delete(BoardVote)
            .where(
                BoardVote.org_id == self.org_id,
                BoardVote.item_id == item_id,
                BoardVote.user_id == user_id,
                BoardVote.symbol == symbol,
            )
            .returning(BoardVote.item_id)
        )
        return await self.session.scalar(stmt) is not None

    async def clear(self, board_id: uuid.UUID) -> set[uuid.UUID]:
        """Every vote on the board, also on what was deleted: undone, it comes back without."""
        items = select(BoardItem.id).where(
            BoardItem.org_id == self.org_id, BoardItem.board_id == board_id
        )
        stmt = delete(BoardVote).where(
            BoardVote.org_id == self.org_id, BoardVote.item_id.in_(items)
        )
        return set(await self.session.scalars(stmt.returning(BoardVote.item_id)))
