"""SQL of boards, scoped by the organisation. A deleted board is found only where asked for
(`deleted=True`, the way back)."""

import uuid
from datetime import datetime

from sqlalchemy import Select, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.boards.item_models import BoardItem, ItemKind
from app.modules.boards.models import Board
from app.modules.spaces.models import Space


class BoardRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def find(
        self,
        board_id: uuid.UUID,
        space_ids: Select[uuid.UUID],
        *,
        lock: bool = False,
        deleted: bool = False,
    ) -> Board | None:
        """In one statement: a board the caller may not see costs what an unknown id costs."""
        stmt = select(Board).where(
            Board.org_id == self.org_id,
            Board.id == board_id,
            Board.deleted_at.is_not(None) if deleted else Board.deleted_at.is_(None),
            Board.space_id.in_(space_ids),
        )
        if lock:
            stmt = stmt.with_for_update(of=Board, key_share=True)
            stmt = stmt.execution_options(populate_existing=True)
        return await self.session.scalar(stmt)

    async def page(
        self, spaces: Select[uuid.UUID] | list[uuid.UUID], after: uuid.UUID | None, limit: int
    ) -> list[Board]:
        """Newest first, by id (UUIDv7)."""
        stmt = select(Board).where(
            Board.org_id == self.org_id, Board.deleted_at.is_(None), Board.space_id.in_(spaces)
        )
        if after is not None:
            stmt = stmt.where(Board.id < after)
        return list(await self.session.scalars(stmt.order_by(Board.id.desc()).limit(limit)))

    async def latest(
        self, spaces: Select[uuid.UUID], after: tuple[datetime, uuid.UUID] | None, limit: int
    ) -> list[tuple[Board, str]]:
        """Of several spaces, the one changed last first, each with its space's name."""
        stmt = (
            select(Board, Space.name)
            .join(Space, Space.id == Board.space_id)
            .where(
                Board.org_id == self.org_id, Board.deleted_at.is_(None), Board.space_id.in_(spaces)
            )
        )
        if after is not None:
            stmt = stmt.where(tuple_(Board.updated_at, Board.id) < after)
        stmt = stmt.order_by(Board.updated_at.desc(), Board.id.desc()).limit(limit)
        return [(board, name) for board, name in await self.session.execute(stmt)]

    async def elements(self, board_ids: list[uuid.UUID]) -> dict[uuid.UUID, int]:
        """How many things lie on each board, connections not counted."""
        stmt = (
            select(BoardItem.board_id, func.count())
            .where(
                BoardItem.org_id == self.org_id,
                BoardItem.board_id.in_(board_ids),
                BoardItem.deleted_at.is_(None),
                BoardItem.kind != ItemKind.CONNECTION,
            )
            .group_by(BoardItem.board_id)
        )
        return {row[0]: row[1] for row in await self.session.execute(stmt)}

    async def lock_space(self, space_id: uuid.UUID) -> bool:
        """The space's row, locked: its boards are made one after the other (the limit)."""
        stmt = (
            select(Space.id)
            .where(Space.org_id == self.org_id, Space.id == space_id)
            .with_for_update(key_share=True)
        )
        return await self.session.scalar(stmt) is not None

    async def count(self, space_id: uuid.UUID) -> int:
        stmt = select(func.count()).where(
            Board.org_id == self.org_id, Board.space_id == space_id, Board.deleted_at.is_(None)
        )
        return int(await self.session.scalar(stmt) or 0)

    async def add(self, board: Board) -> Board:
        self.session.add(board)
        await self.session.flush()
        return board
