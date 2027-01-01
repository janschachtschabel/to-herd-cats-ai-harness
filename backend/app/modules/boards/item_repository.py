"""SQL of what lies on a board, scoped by the organisation and the board."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.boards.image_models import BoardImage
from app.modules.boards.item_models import BoardItem, ItemKind


@dataclass(frozen=True, slots=True)
class Tally:
    elements: int
    connections: int
    images: int


class BoardItemRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID, board_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id
        self.board_id = board_id

    async def after(self, revision: int, limit: int, *, live: bool) -> list[BoardItem]:
        """In the order of their last change; `live`: without the deleted ones."""
        stmt = select(BoardItem).where(
            BoardItem.org_id == self.org_id,
            BoardItem.board_id == self.board_id,
            BoardItem.revision > revision,
        )
        if live:
            stmt = stmt.where(BoardItem.deleted_at.is_(None))
        stmt = stmt.order_by(BoardItem.revision).limit(limit)
        return list(await self.session.scalars(stmt.execution_options(populate_existing=True)))

    async def named(self, ids: Collection[uuid.UUID]) -> dict[uuid.UUID, BoardItem]:
        """The board's items of these ids, deleted ones too, as stored now."""
        stmt = select(BoardItem).where(
            BoardItem.org_id == self.org_id,
            BoardItem.board_id == self.board_id,
            BoardItem.id.in_(ids),
        )
        rows = await self.session.scalars(stmt.execution_options(populate_existing=True))
        return {item.id: item for item in rows}

    async def taken(self, ids: Collection[uuid.UUID]) -> list[uuid.UUID]:
        """Which of these ids any item has already (an id is unique everywhere)."""
        stmt = select(BoardItem.id).where(BoardItem.id.in_(ids)).order_by(BoardItem.id)
        return list(await self.session.scalars(stmt))

    async def connections_of(
        self, ids: Collection[uuid.UUID], *, deleted: bool = False
    ) -> list[BoardItem]:
        """The connections that begin or end at one of these: those there, or the deleted."""
        stmt = select(BoardItem).where(
            BoardItem.org_id == self.org_id,
            BoardItem.board_id == self.board_id,
            BoardItem.deleted_at.is_not(None) if deleted else BoardItem.deleted_at.is_(None),
            or_(BoardItem.source_id.in_(ids), BoardItem.target_id.in_(ids)),
        )
        return list(await self.session.scalars(stmt.order_by(BoardItem.id)))

    async def tally(self) -> Tally:
        connects = BoardItem.kind == ItemKind.CONNECTION
        stmt = select(
            func.count().filter(~connects),
            func.count().filter(connects),
            func.count().filter(BoardItem.kind == ItemKind.IMAGE),
        ).where(
            BoardItem.org_id == self.org_id,
            BoardItem.board_id == self.board_id,
            BoardItem.deleted_at.is_(None),
        )
        elements, connections, images = (await self.session.execute(stmt)).one()
        return Tally(elements, connections, images)

    async def picture(self, item_id: uuid.UUID) -> bytes | None:
        """Of an element that is there."""
        return await self.session.scalar(self._of(item_id, select(BoardImage.data)))

    async def has_picture(self, item_id: uuid.UUID) -> bool:
        return await self.session.scalar(self._of(item_id, select(BoardImage.item_id))) is not None

    def _of[T](self, item_id: uuid.UUID, stmt: Select[T]) -> Select[T]:
        return stmt.join(BoardItem, BoardItem.id == BoardImage.item_id).where(
            BoardItem.org_id == self.org_id,
            BoardItem.board_id == self.board_id,
            BoardItem.id == item_id,
            BoardItem.deleted_at.is_(None),
        )

    async def pictures_kept(self) -> int:
        """Stored for the board, those of deleted elements too."""
        stmt = (
            select(func.count())
            .select_from(BoardImage)
            .join(BoardItem, BoardItem.id == BoardImage.item_id)
            .where(BoardItem.org_id == self.org_id, BoardItem.board_id == self.board_id)
        )
        return await self.session.scalar(stmt) or 0

    async def add(self, items: list[BoardItem]) -> None:
        self.session.add_all(items)
        await self.session.flush()
