"""Queueing attachments for conversion (plan M5 rest, decisions 2, 5 and 8): a file of a
type the bounded child converts (`conversion/registry.IN_A_CHILD`: plain text,
Markdown, CSV, HTML) gets a row `queued` in the transaction that adds it (the upload
and the wiki import alike); any other type gets none, so it shows no state at all.

`markdown` gives the row with its text (the preview, task 4) to whoever reads the
attachment's page. `retry` puts a failed one back into the queue ("Neu umwandeln"):
`page.edit` on the attachment's page, at the row's `version`; the row due at once and
its lease let go, so a worker still working an old lease writes nothing. Routes in
`conversion_router.py`."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import Conflict, NotFound
from app.modules.audit.recorder import record
from app.modules.conversion.registry import IN_A_CHILD
from app.modules.wiki.attachments_repository import AttachmentRepository
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.conversion_repository import ConversionRepository
from app.modules.wiki.models import Attachment, Page
from app.modules.wiki.visibility import PageReader

CONVERTED = IN_A_CHILD  # the types that get a row
RETRIED = "attachment.conversion_retried"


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

    async def markdown(self, actor: Actor, attachment_id: uuid.UUID) -> AttachmentConversion:
        """The row with its text (the preview): as the download reaches the file, 404
        like an unknown attachment otherwise; `attachment.not_convertible` without a
        row. The text is only ever loaded here and by `conversion_pages`."""
        await reach(self.session, actor, attachment_id)
        return await self.row(attachment_id, text=True)

    async def row(
        self, attachment_id: uuid.UUID, *, lock: bool = False, text: bool = False
    ) -> AttachmentConversion:
        row = await self.rows.get(attachment_id, lock=lock, text=text)
        if row is None:
            raise NotFound(code="attachment.not_convertible")
        return row

    async def retry(
        self, actor: Actor, attachment_id: uuid.UUID, version: int
    ) -> tuple[Attachment, AttachmentConversion]:
        """A failed conversion queued again, with its attachment (the route answers
        both, review M5 RA4-6); 404 like an unknown attachment for one
        whose page she cannot read, `attachment.not_convertible` without a row.
        Audited `attachment.conversion_retried` (the page's id only)."""
        attachment, page = await reach(self.session, actor, attachment_id)
        await PageReader(self.session).require_in_space(actor, Action.PAGE_EDIT, page)
        row = await self.row(attachment_id, lock=True)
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
        details = {"page_id": str(page.id)}
        await record(self.session, actor, RETRIED, "attachment", attachment.id, details)
        return attachment, row


async def reach(
    session: AsyncSession, actor: Actor, attachment_id: uuid.UUID
) -> tuple[Attachment, Page]:
    """The attachment and its page if the actor may read the page (as its download
    does: an admin outside the space by its id, the look audited); otherwise the same
    404 as for an unknown id (U2)."""
    reader = PageReader(session)
    attachment = await AttachmentRepository(session, reader.scope(actor)).get(attachment_id)
    if attachment is None:
        raise NotFound(code="attachment.not_found")
    try:
        page = await reader.readable(actor, attachment.page_id)
    except NotFound:
        raise NotFound(code="attachment.not_found") from None
    return attachment, page
