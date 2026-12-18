"""An attachment's converted text for an agent's tool (plan M5 rest, task 5, decision
10, U2, U3): only where its page is readable for the run (`PageReader.for_ai`: the
rights, the run's read scope, drafts only where it sees drafts, no page locked for AI,
no space whose policy is `none`) **and** AI may read the attachment
(`ai_readable(Attachment, …)`); anything else is the same 404 as an unknown id. Whether
the run's connection may receive it is the run's check, as for a page."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.errors import NotFound
from app.modules.wiki.file_reading_repository import AiAttachment, FileReadingRepository
from app.modules.wiki.models import Page
from app.modules.wiki.visibility import PageReader

__all__ = ["AiAttachment", "for_ai"]


async def for_ai(
    session: AsyncSession, actor: Actor, attachment_id: uuid.UUID
) -> tuple[AiAttachment, Page]:
    found = await FileReadingRepository(session, actor.org_id).attachment(attachment_id)
    if found is None:
        raise NotFound(code="attachment.not_found")
    try:
        page = await PageReader(session).for_ai(actor, found.page_id)
    except NotFound:
        raise NotFound(code="attachment.not_found") from None
    return found, page
