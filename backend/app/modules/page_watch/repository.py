"""SQL of who watches which page. A page lies below another when its path begins with the
other's (`wiki/tree.py`); both are compared as they stand now."""

import uuid

from sqlalchemy import ColumnElement, and_, delete, func, literal, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access_repository import person_reads_space
from app.modules.page_watch.models import PageWatch, WatchedAbove
from app.modules.users.models import User
from app.modules.wiki.models import Page


def _above(page: Page) -> ColumnElement[bool]:
    """`Page` rows further up than `page`."""
    return and_(
        Page.org_id == page.org_id,
        Page.space_id == page.space_id,
        func.starts_with(page.path, Page.path + "/"),
    )


class PageWatchRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    def _hers(self, user_id: uuid.UUID) -> ColumnElement[bool]:
        return and_(PageWatch.org_id == self.org_id, PageWatch.user_id == user_id)

    async def page(self, seen: ColumnElement[bool], page_id: uuid.UUID) -> Page | None:
        found: Page | None = await self.session.scalar(select(Page).where(seen, Page.id == page_id))
        return found

    async def get(self, user_id: uuid.UUID, page_id: uuid.UUID) -> bool | None:
        """Whether she watches the page with those below it; None: not at all."""
        stmt = select(PageWatch.with_children).where(
            self._hers(user_id), PageWatch.page_id == page_id
        )
        found: bool | None = await self.session.scalar(stmt)
        return found

    async def above(self, user_id: uuid.UUID, page: Page) -> WatchedAbove | None:
        """The nearest page above that she watches with everything below it."""
        stmt = (
            select(Page.id, Page.title)
            .join(PageWatch, PageWatch.page_id == Page.id)
            .where(self._hers(user_id), PageWatch.with_children, _above(page))
            .order_by(func.length(Page.path).desc())
            .limit(1)
        )
        row = (await self.session.execute(stmt)).first()
        return WatchedAbove(row[0], row[1]) if row else None

    async def count(self, user_id: uuid.UUID, seen: ColumnElement[bool]) -> int:
        """Of the pages she may read now: nothing tells her of the others."""
        stmt = (
            select(func.count())
            .select_from(PageWatch)
            .join(Page, Page.id == PageWatch.page_id)
            .where(self._hers(user_id), seen)
        )
        return int(await self.session.scalar(stmt) or 0)

    async def put(self, user_id: uuid.UUID, page_id: uuid.UUID, with_children: bool) -> None:
        stmt = insert(PageWatch).values(
            org_id=self.org_id, user_id=user_id, page_id=page_id, with_children=with_children
        )
        await self.session.execute(
            stmt.on_conflict_do_update(
                index_elements=["user_id", "page_id"], set_={"with_children": with_children}
            )
        )

    async def remove(self, user_id: uuid.UUID, page_id: uuid.UUID) -> None:
        await self.session.execute(
            delete(PageWatch).where(self._hers(user_id), PageWatch.page_id == page_id)
        )

    async def watchers(self, page: Page, *, but: uuid.UUID) -> list[uuid.UUID]:
        """Who watches the page, or one above it with everything below, and reads its
        space now as a member (never by admin power); without `but`, who changed it."""
        watches = (
            select(PageWatch.user_id)
            .join(Page, Page.id == PageWatch.page_id)
            .where(
                PageWatch.org_id == self.org_id,
                or_(Page.id == page.id, and_(PageWatch.with_children, _above(page))),
            )
        )
        stmt = (
            select(User.id)
            .where(
                User.org_id == self.org_id,
                User.id != but,
                User.id.in_(watches),
                person_reads_space(literal(page.space_id), by_admin_power=False),
            )
            .order_by(User.id)
        )
        return list(await self.session.scalars(stmt))
