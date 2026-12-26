"""The SQL of a space seen as a vault: pages and files without their contents."""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import ColumnElement, exists, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.tags.models import SubjectType, Tagging
from app.modules.wiki.models import Attachment, Page, PageStatus, SpaceFilesPage
from app.modules.wiki.vault import links
from app.modules.wiki.visibility import PageReader


@dataclass(frozen=True, slots=True)
class PageRow:
    id: uuid.UUID
    parent_id: uuid.UUID | None
    title: str
    status: PageStatus
    no_ai: bool
    version: int
    sort_order: int
    filled: bool  # text, properties or tags of its own


@dataclass(frozen=True, slots=True)
class FileRow:
    id: uuid.UUID
    page_id: uuid.UUID
    filename: str
    mime: str
    size: int
    sha256: str
    version: int
    vault_path: str | None


class VaultRepository:
    def __init__(self, session: AsyncSession, actor: Actor, space_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = actor.org_id
        self.space_id = space_id
        self.seen: ColumnElement[bool] = PageReader(session).seen(actor)

    async def pages(self) -> list[PageRow]:
        """What the actor sees of the space's tree, in the order the pages were made."""
        tagged = exists().where(
            Tagging.org_id == self.org_id,
            Tagging.subject_type == SubjectType.PAGE,
            Tagging.subject_id == Page.id,
        )
        rows = await self.session.execute(
            select(
                Page.id,
                Page.parent_id,
                Page.title,
                Page.status,
                Page.no_ai,
                Page.version,
                Page.sort_order,
                ((Page.content_md != "") | (Page.properties != "") | tagged),
            )
            .where(self.seen, Page.space_id == self.space_id)
            .order_by(Page.id)
        )
        return [PageRow(*row) for row in rows]

    async def files(self) -> list[FileRow]:
        rows = await self.session.execute(
            select(
                Attachment.id,
                Attachment.page_id,
                Attachment.filename,
                Attachment.mime,
                Attachment.size,
                Attachment.sha256,
                Attachment.version,
                Attachment.vault_path,
            )
            .join(Page, Page.id == Attachment.page_id)
            .where(self.seen, Attachment.space_id == self.space_id)
            .order_by(Attachment.id)
        )
        return [FileRow(*row) for row in rows]

    async def contents(self, page_ids: list[uuid.UUID]) -> list[Page]:
        """Of these pages those the actor sees now."""
        stmt = select(Page).where(self.seen, Page.space_id == self.space_id, Page.id.in_(page_ids))
        return list(await self.session.scalars(stmt))

    async def stored(self, file_ids: list[uuid.UUID]) -> list[tuple[uuid.UUID, str, bool]]:
        """(id, storage key, whether locked for AI, itself or with its page) of those files
        the actor sees now."""
        rows = await self.session.execute(
            select(Attachment.id, Attachment.storage_key, Attachment.no_ai | Page.no_ai)
            .join(Page, Page.id == Attachment.page_id)
            .where(self.seen, Attachment.space_id == self.space_id, Attachment.id.in_(file_ids))
        )
        return [(id_, key, no_ai) for id_, key, no_ai in rows]

    async def files_page(self) -> uuid.UUID | None:
        """The space's page for loose files (`space_files.py`)."""
        return await self.session.scalar(
            select(SpaceFilesPage.page_id).where(
                SpaceFilesPage.org_id == self.org_id, SpaceFilesPage.space_id == self.space_id
            )
        )

    async def files_on(self, page_ids: list[uuid.UUID]) -> list[uuid.UUID]:
        """The files of these pages, whether they are in the trash or not."""
        rows = await self.session.scalars(
            select(Attachment.id).where(
                Attachment.org_id == self.org_id,
                Attachment.space_id == self.space_id,
                Attachment.page_id.in_(page_ids),
            )
        )
        return list(rows)

    async def in_trash(self, file_ids: Iterable[uuid.UUID]) -> set[uuid.UUID]:
        """Of these files those that belong to a page in the trash."""
        rows = await self.session.scalars(
            select(Attachment.id)
            .join(Page, Page.id == Attachment.page_id)
            .where(
                Attachment.org_id == self.org_id,
                Attachment.space_id == self.space_id,
                Attachment.id.in_(list(file_ids)),
                Page.trashed_at.is_not(None),
            )
        )
        return set(rows)

    async def shown(
        self, *, files: set[uuid.UUID] | None = None, pages: list[uuid.UUID] | None = None
    ) -> dict[uuid.UUID, uuid.UUID]:
        """The files (of `files`) that published pages (of `pages`) show, each with one such
        page, one open to AI first. Drafts do not count: they would hide a file."""
        stmt = (
            select(Page.id, Page.content_md)
            .where(
                self.seen,
                Page.space_id == self.space_id,
                Page.status == PageStatus.PUBLISHED,
                Page.content_md.contains("/api/attachments/"),
            )
            .order_by(Page.no_ai, Page.id)
        )
        if pages is not None:
            stmt = stmt.where(Page.id.in_(pages))
        found: dict[uuid.UUID, uuid.UUID] = {}
        for page_id, content in await self.session.execute(stmt):
            for file_id in links.linked(content):
                if files is None or file_id in files:
                    found.setdefault(file_id, page_id)
        return found

    async def lock(self, file_ids: list[uuid.UUID]) -> None:
        """AI may not read these files from now on."""
        await self.session.execute(
            update(Attachment)
            .where(
                Attachment.org_id == self.org_id,
                Attachment.space_id == self.space_id,
                Attachment.id.in_(file_ids),
                ~Attachment.no_ai,
            )
            .values(no_ai=True, version=Attachment.version + 1)
            .execution_options(synchronize_session="fetch")
        )

    async def hand_over(self, file_ids: Iterable[uuid.UUID], page_id: uuid.UUID) -> None:
        """The files belong to another page of the space now. Locked for AI by the page they
        leave or the one they come to, they are so themselves from then on."""
        locked = exists().where(
            Page.org_id == self.org_id,
            or_(Page.id == Attachment.page_id, Page.id == page_id),
            Page.no_ai,
        )
        await self.session.execute(
            update(Attachment)
            .where(
                Attachment.org_id == self.org_id,
                Attachment.space_id == self.space_id,
                Attachment.id.in_(list(file_ids)),
            )
            .values(
                page_id=page_id,
                version=Attachment.version + 1,
                no_ai=Attachment.no_ai | locked.correlate(Attachment),
            )
            .execution_options(synchronize_session="fetch")
        )
