"""The SQL of an attachment as an agent reads it (plan M5 rest, task 5): the attachment
only where AI may read it (`ai_readable`: its space's policy not `none`, neither it nor
its page locked for AI), with its conversion's state and, when done, its text."""

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.policy_filters import ai_readable
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.models import Attachment


@dataclass(frozen=True, slots=True)
class AiAttachment:
    """Plain values: the attachment, its page, and its conversion (`state` None without
    one; `markdown` only when done)."""

    id: uuid.UUID
    page_id: uuid.UUID
    space_id: uuid.UUID
    filename: str
    state: ConversionState | None
    markdown: str | None
    truncated: bool


class FileReadingRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def attachment(self, attachment_id: uuid.UUID) -> AiAttachment | None:
        """The attachment if AI may read it, in one statement; its text only when its
        conversion is done."""
        stmt = (
            select(
                Attachment.id,
                Attachment.page_id,
                Attachment.space_id,
                Attachment.filename,
                AttachmentConversion.state,
                AttachmentConversion.markdown,
                AttachmentConversion.truncated,
            )
            .outerjoin(
                AttachmentConversion,
                (AttachmentConversion.attachment_id == Attachment.id)
                & (AttachmentConversion.org_id == self.org_id),
            )
            .where(Attachment.id == attachment_id, ai_readable(Attachment, self.org_id))
        )
        row = (await self.session.execute(stmt)).one_or_none()
        if row is None:
            return None
        state = None if row.state is None else ConversionState(row.state)
        return AiAttachment(
            row.id,
            row.page_id,
            row.space_id,
            row.filename,
            state,
            row.markdown if state == ConversionState.DONE else None,
            bool(row.truncated) and state == ConversionState.DONE,
        )

    async def of_page(
        self, page_id: uuid.UUID, limit: int
    ) -> list[tuple[uuid.UUID, str, str | None]]:
        """(id, name, the conversion's state) of the page's files AI may read, the newest
        first; whoever asks has read the page."""
        stmt = (
            select(Attachment.id, Attachment.filename, AttachmentConversion.state)
            .outerjoin(
                AttachmentConversion,
                (AttachmentConversion.attachment_id == Attachment.id)
                & (AttachmentConversion.org_id == self.org_id),
            )
            .where(Attachment.page_id == page_id, ai_readable(Attachment, self.org_id))
            .order_by(Attachment.id.desc())
            .limit(limit)
        )
        return [(row[0], row[1], row[2]) for row in await self.session.execute(stmt)]

    async def still_open(self, attachment_ids: set[uuid.UUID]) -> set[uuid.UUID]:
        """Those of them still there and not locked for AI (their own lock)."""
        stmt = select(Attachment.id).where(
            Attachment.org_id == self.org_id,
            Attachment.id.in_(sorted(attachment_ids)),
            Attachment.no_ai.is_(False),
        )
        return set(await self.session.scalars(stmt))
