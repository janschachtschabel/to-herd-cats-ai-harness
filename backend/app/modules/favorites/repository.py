"""SQL of a person's favourites and of the names of pages and tickets. The rights are part
of each statement: `Reach` says what she reads now, in spaces she belongs to."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy import (
    ColumnElement,
    Integer,
    Select,
    and_,
    delete,
    exists,
    func,
    literal,
    or_,
    select,
    type_coerce,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.favorites.models import Favorite, Target, TargetKind
from app.modules.spaces.models import Space
from app.modules.tickets.models import WorkItem
from app.modules.wiki.models import Page

_COLUMN = {TargetKind.PAGE: Favorite.page_id, TargetKind.TICKET: Favorite.ticket_id}
_NUMBER: ColumnElement[int | None] = type_coerce(WorkItem.number, Integer)


@dataclass(frozen=True, slots=True)
class Reach:
    pages: ColumnElement[bool]
    tickets: ColumnElement[bool]


class FavoriteRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID, user_id: uuid.UUID) -> None:
        self.session = session
        self.mine = and_(Favorite.org_id == org_id, Favorite.user_id == user_id)
        self.keys = {"org_id": org_id, "user_id": user_id}

    async def page(
        self, reach: Reach, after: uuid.UUID | None, limit: int
    ) -> list[tuple[uuid.UUID, Target]]:
        """Newest first; what she may not read now is left out."""
        stmt = (
            select(
                Favorite.id,
                Page.id,
                func.coalesce(Page.id, WorkItem.id),
                func.coalesce(Page.title, WorkItem.title),
                WorkItem.number,
                Space.id,
                Space.name,
            )
            .select_from(Favorite)
            .outerjoin(Page, and_(Page.id == Favorite.page_id, reach.pages))
            .outerjoin(WorkItem, and_(WorkItem.id == Favorite.ticket_id, reach.tickets))
            .join(Space, Space.id == func.coalesce(Page.space_id, WorkItem.space_id))
            .where(self.mine)
            .order_by(Favorite.id.desc())
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(Favorite.id < after)
        return [
            (row[0], Target(TargetKind.PAGE if row[1] else TargetKind.TICKET, *row[2:]))
            for row in await self.session.execute(stmt)
        ]

    async def named(
        self, reach: Reach, kind: TargetKind, ids: Collection[uuid.UUID]
    ) -> list[Target]:
        """Those of the pages or tickets she reads now."""
        if not ids:
            return []
        if kind == TargetKind.PAGE:
            stmt: Select[uuid.UUID, str, int | None, uuid.UUID, str] = (
                select(Page.id, Page.title, literal(None), Space.id, Space.name)
                .join(Space, Space.id == Page.space_id)
                .where(reach.pages, Page.id.in_(ids))
            )
        else:
            stmt = (
                select(WorkItem.id, WorkItem.title, _NUMBER, Space.id, Space.name)
                .join(Space, Space.id == WorkItem.space_id)
                .where(reach.tickets, WorkItem.id.in_(ids))
            )
        return [Target(kind, *row) for row in await self.session.execute(stmt)]

    async def has(self, kind: TargetKind, id_: uuid.UUID) -> bool:
        stmt = select(Favorite.id).where(self.mine, _COLUMN[kind] == id_)
        return await self.session.scalar(stmt) is not None

    async def count(self, reach: Reach) -> int:
        """Of those she may read now: what the list leaves out she could not let go of."""
        pages = exists().where(Page.id == Favorite.page_id, reach.pages)
        tickets = exists().where(WorkItem.id == Favorite.ticket_id, reach.tickets)
        stmt = select(func.count()).select_from(Favorite).where(self.mine, or_(pages, tickets))
        return int(await self.session.scalar(stmt) or 0)

    async def add(self, kind: TargetKind, id_: uuid.UUID) -> None:
        values = {**self.keys, _COLUMN[kind].key: id_}
        await self.session.execute(insert(Favorite).values(values).on_conflict_do_nothing())

    async def remove(self, kind: TargetKind, id_: uuid.UUID) -> None:
        await self.session.execute(delete(Favorite).where(self.mine, _COLUMN[kind] == id_))
