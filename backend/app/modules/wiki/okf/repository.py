"""The SQL of a space seen as an OKF bundle, beside `vault/tree_repository.py`: names in
the tree and who wrote what when."""

import uuid
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on

from app.core.principal import PrincipalType
from app.modules.wiki.models import Page, PageVersion, VersionSource
from app.modules.wiki.okf.paths import PageRow
from app.modules.wiki.vault.tree_repository import VaultRepository


class Written(NamedTuple):
    page_id: uuid.UUID
    number: int
    author_type: PrincipalType
    author_id: uuid.UUID
    source: VersionSource
    at: datetime


_WRITTEN = (
    PageVersion.page_id,
    PageVersion.number,
    PageVersion.author_type,
    PageVersion.author_id,
    PageVersion.source,
    PageVersion.created_at,
)


class OkfRepository(VaultRepository):
    async def named(self) -> list[PageRow]:
        """What the actor sees of the space's tree."""
        rows = await self.session.execute(
            select(Page.id, Page.parent_id, Page.slug, Page.title, Page.sort_order)
            .where(self.seen, Page.space_id == self.space_id)
            .order_by(Page.id)
        )
        return [PageRow(*row) for row in rows]

    async def newest(self, page_ids: list[uuid.UUID]) -> dict[uuid.UUID, Written]:
        """The newest version of each of these pages the actor sees."""
        rows = await self.session.execute(
            select(*_WRITTEN)
            .ext(distinct_on(PageVersion.page_id))
            .join(Page, Page.id == PageVersion.page_id)
            .where(self.seen, Page.space_id == self.space_id, Page.id.in_(page_ids))
            .order_by(PageVersion.page_id, PageVersion.number.desc())
        )
        return {row[0]: Written(*row) for row in rows}

    async def recent(self, limit: int) -> list[Written]:
        """The space's last versions, the newest first."""
        rows = await self.session.execute(
            select(*_WRITTEN)
            .join(Page, Page.id == PageVersion.page_id)
            .where(self.seen, Page.space_id == self.space_id)
            .order_by(PageVersion.created_at.desc(), PageVersion.id.desc())
            .limit(limit)
        )
        return [Written(*row) for row in rows]
