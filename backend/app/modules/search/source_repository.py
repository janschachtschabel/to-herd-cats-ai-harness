"""The sources as indexing reads and holds them (plan M5 rest decision 15, task 11):
pages, tickets and converted files. Every statement names the organisation."""

import uuid
from dataclasses import dataclass

from sqlalchemy import ColumnElement, Select, and_, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import DataLocation
from app.modules.ai.policy_filters import ai_readable, ai_space_ids
from app.modules.search.chunk_models import SourceType
from app.modules.tickets.models import WorkItem
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.models import Attachment, Page

LOCAL = DataLocation.LOCAL  # the model runs here (decision 15)


@dataclass(frozen=True)
class Source:
    """What a job reads: the text to cut (title first), the version of that text
    (`SearchChunk.source_version`), and whether it may be indexed (`eligible`: policy,
    lock, trash); None: gone."""

    title: str
    body: str
    version: int
    eligible: bool


class SourceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def read(
        self, org_id: uuid.UUID, kind: SourceType, source_id: uuid.UUID
    ) -> Source | None:
        stmt: Select[str, str | None, int, bool]
        if kind is SourceType.PAGE:
            stmt = select(
                Page.title,
                Page.content_md,
                Page.text_version,
                and_(Page.trashed_at.is_(None), ai_readable(Page, org_id, LOCAL)),
            ).where(Page.org_id == org_id, Page.id == source_id)
        elif kind is SourceType.TICKET:
            stmt = select(
                WorkItem.title,
                WorkItem.description_md,
                WorkItem.text_version,
                WorkItem.space_id.in_(ai_space_ids(org_id, LOCAL)),
            ).where(WorkItem.org_id == org_id, WorkItem.id == source_id)
        else:
            live_pages = select(Page.id).where(Page.org_id == org_id, Page.trashed_at.is_(None))
            stmt = (
                select(
                    literal(""),  # the name stays out: the search shows and finds it
                    AttachmentConversion.markdown,
                    AttachmentConversion.version,
                    and_(
                        AttachmentConversion.state == ConversionState.DONE.value,
                        ai_readable(Attachment, org_id, LOCAL),
                        Attachment.page_id.in_(live_pages),
                    ),
                )
                .join(Attachment, Attachment.id == AttachmentConversion.attachment_id)
                .where(AttachmentConversion.org_id == org_id, Attachment.id == source_id)
            )
        row = (await self.session.execute(stmt)).one_or_none()
        if row is None:
            return None
        return Source(row[0], row[1] or "", row[2], bool(row[3]))

    async def hold(self, org_id: uuid.UUID, kind: SourceType, source_id: uuid.UUID) -> bool:
        """The source's rows held (`FOR SHARE`) against a change until the transaction
        ends; False while somebody is changing one of them. A row that is gone is held
        by nobody: True."""
        if kind is SourceType.PAGE:
            return await self._share(Page, Page.org_id == org_id, Page.id == source_id)
        if kind is SourceType.TICKET:
            return await self._share(WorkItem, WorkItem.org_id == org_id, WorkItem.id == source_id)
        at = select(Attachment.page_id).where(
            Attachment.org_id == org_id, Attachment.id == source_id
        )
        page_id = await self.session.scalar(at)
        return page_id is None or (
            await self._share(Page, Page.org_id == org_id, Page.id == page_id)
            and await self._share(
                Attachment, Attachment.org_id == org_id, Attachment.id == source_id
            )
            and await self._share(
                AttachmentConversion,
                AttachmentConversion.org_id == org_id,
                AttachmentConversion.attachment_id == source_id,
            )
            and await self.session.scalar(at) in (page_id, None)
        )

    async def _share(
        self,
        model: type[Page | WorkItem | Attachment | AttachmentConversion],
        *where: ColumnElement[bool],
    ) -> bool:
        one = select(literal(1)).select_from(model).where(*where)
        if await self.session.scalar(one.with_for_update(read=True, skip_locked=True)):
            return True
        return await self.session.scalar(one) is None
