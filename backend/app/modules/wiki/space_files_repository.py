import uuid
from collections.abc import Collection

from sqlalchemy import ColumnElement, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wiki.models import Attachment, Page, PageStatus, SpaceFilesPage


class SpaceFilesRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def newest(
        self,
        seen: ColumnElement[bool],
        space_id: uuid.UUID,
        text: str,
        before: uuid.UUID | None,
        limit: int,
    ) -> list[tuple[Attachment, str]]:
        """The space's files on pages that are `seen`, newest first, each with its
        page's title; `text` is part of the file's name (`%` and `_` literally)."""
        stmt = (
            select(Attachment, Page.title)
            .join(Page, Page.id == Attachment.page_id)
            .where(
                seen,
                Attachment.space_id == space_id,
                Attachment.filename.icontains(text, autoescape=True),
            )
            .order_by(Attachment.id.desc())
            .limit(limit)
        )
        if before is not None:
            stmt = stmt.where(Attachment.id < before)
        return [(attachment, title) for attachment, title in await self.session.execute(stmt)]

    async def live_page(self, org_id: uuid.UUID, space_id: uuid.UUID) -> Page | None:
        """The page for loose files, unless it is in the trash or gone."""
        return await self.session.scalar(
            select(Page)
            .join(SpaceFilesPage, SpaceFilesPage.page_id == Page.id)
            .where(
                Page.org_id == org_id,
                Page.space_id == space_id,
                Page.trashed_at.is_(None),
                SpaceFilesPage.space_id == space_id,
            )
        )

    async def top_page(
        self, org_id: uuid.UUID, space_id: uuid.UUID, title: str, titles: Collection[str]
    ) -> Page | None:
        """The space's published top-level page with one of the `titles`: `title` first,
        then the oldest."""
        return await self.session.scalar(
            select(Page)
            .where(
                Page.org_id == org_id,
                Page.space_id == space_id,
                Page.parent_id.is_(None),
                Page.trashed_at.is_(None),
                Page.status == PageStatus.PUBLISHED,
                Page.title.in_(titles),
            )
            .order_by((Page.title == title).desc(), Page.id)
            .limit(1)
        )

    async def set_page(self, org_id: uuid.UUID, space_id: uuid.UUID, page_id: uuid.UUID) -> None:
        row = insert(SpaceFilesPage).values(space_id=space_id, org_id=org_id, page_id=page_id)
        await self.session.execute(
            row.on_conflict_do_update(
                index_elements=[SpaceFilesPage.space_id], set_={"page_id": row.excluded.page_id}
            )
        )
