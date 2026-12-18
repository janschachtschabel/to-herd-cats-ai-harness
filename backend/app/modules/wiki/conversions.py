"""Queueing attachments for conversion (plan M5 rest, decisions 2, 5 and 8): a file of a
type the bounded child converts (`conversion/registry.IN_A_CHILD`: plain text,
Markdown, CSV, HTML) gets a row `queued` in the transaction that adds it (the upload
and the wiki import alike); any other type gets none, so it shows no state at all.

`retry` puts a failed one back into the queue ("Neu umwandeln", the route is task 4's):
`page.edit` on the attachment's page, at the row's `version`; the row due at once and
its lease let go, so a worker still working an old lease writes nothing."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, NotFound
from app.modules.conversion.registry import IN_A_CHILD
from app.modules.wiki.attachments_repository import AttachmentRepository
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.conversion_repository import ConversionRepository
from app.modules.wiki.models import Attachment
from app.modules.wiki.visibility import PageReader

CONVERTED = IN_A_CHILD  # the types that get a row


class ConversionService:
    def __init__(self, session: AsyncSession, *, clock: Clock = SYSTEM_CLOCK) -> None:
        self.session = session
        self.clock = clock
        self.rows = ConversionRepository(session)

    async def enqueue(self, attachment: Attachment) -> None:
        """A row `queued` and due now for a convertible attachment; nothing else."""
        if attachment.mime not in CONVERTED:
            return
        await self.rows.add(
            AttachmentConversion(
                attachment_id=attachment.id,
                org_id=attachment.org_id,
                state=ConversionState.QUEUED,
                next_attempt_at=self.clock.now(),
            )
        )

    async def retry(
        self, actor: Actor, attachment_id: uuid.UUID, version: int
    ) -> AttachmentConversion:
        """A failed conversion queued again; 404 like an unknown attachment for one
        whose page she cannot read, `attachment.not_convertible` without a row."""
        reader = PageReader(self.session)
        attachment = await AttachmentRepository(self.session, reader.scope(actor)).get(
            attachment_id
        )
        if attachment is None:
            raise NotFound(code="attachment.not_found")
        try:
            page = await reader.readable(actor, attachment.page_id)
        except NotFound:
            raise NotFound(code="attachment.not_found") from None
        await reader.require_in_space(actor, Action.PAGE_EDIT, page)
        row = await self.rows.get(attachment_id, lock=True)
        if row is None:
            raise NotFound(code="attachment.not_convertible")
        if row.version != version:
            raise Conflict(
                code="attachment.conversion_version_conflict",
                details={"current_version": row.version},
            )
        if row.state != ConversionState.FAILED:
            raise Conflict(code="attachment.conversion_state", details={"state": row.state})
        row.state = ConversionState.QUEUED
        row.error_code = None
        row.converted_at = None
        row.attempts = 0
        row.next_attempt_at = self.clock.now()
        row.leased_until = None
        row.version += 1
        await self.session.flush()
        return row
