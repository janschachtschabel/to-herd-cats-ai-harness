"""Routes of a converted file (plan M5 rest, decision 8, task 4), each at the
attachment and reached as its download is (a page she cannot read: 404
`attachment.not_found`, as for an id nobody has): the preview, "Neu umwandeln" and
"Als Seite anlegen". Included with `COUNTED` (`web/api_routes.py`): the two writes
count against the write limit, the preview does not."""

import uuid

from fastapi import APIRouter, Response

from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.wiki.attachment_schemas import AttachmentOut
from app.modules.wiki.attachments import AttachmentService
from app.modules.wiki.conversion_pages import AsPage
from app.modules.wiki.conversion_schemas import (
    AttachmentMarkdownOut,
    AttachmentPageIn,
    AttachmentPageOut,
    ConversionRetryIn,
)
from app.modules.wiki.conversions import ConversionService
from app.modules.wiki.present import page_out

conversions = APIRouter(prefix="/attachments", tags=["wiki"])


@conversions.get("/{attachment_id}/markdown", response_model=AttachmentMarkdownOut)
async def attachment_markdown(
    attachment_id: uuid.UUID, response: Response, actor: ActorDep, session: SessionDep
) -> AttachmentMarkdownOut:
    """The file's conversion and, once done, its Markdown (404
    `attachment.not_convertible` for a file of a type that is not converted)."""
    row = await ConversionService(session).markdown(actor, attachment_id)
    response.headers["Cache-Control"] = "private, no-cache"
    return AttachmentMarkdownOut.of(row)


@conversions.post("/{attachment_id}/conversion", response_model=AttachmentOut)
async def retry_attachment_conversion(
    attachment_id: uuid.UUID, body: ConversionRetryIn, actor: ActorDep, session: SessionDep
) -> AttachmentOut:
    """„Neu umwandeln“: a failed conversion queued again (`page.edit` on its page; 409
    `attachment.conversion_state` with `details.state` unless failed, 409
    `attachment.conversion_version_conflict` at another version)."""
    row = await ConversionService(session).retry(actor, attachment_id, body.version)
    attachment = await AttachmentService(session).repo(actor).get(attachment_id)
    assert attachment is not None  # reached by `retry` in this transaction
    return AttachmentOut.of(attachment, row)


@conversions.post("/{attachment_id}/page", response_model=AttachmentPageOut, status_code=201)
async def attachment_as_page(
    attachment_id: uuid.UUID, body: AttachmentPageIn, actor: ActorDep, session: SessionDep
) -> AttachmentPageOut:
    """„Als Seite anlegen“: a draft of the converted text in `space_id` (`page.create`
    there; 409 `attachment.not_converted` unless done); locked for AI when the file or
    its page is."""
    page, truncated = await AsPage(session).create(
        actor, attachment_id, space_id=body.space_id, parent_id=body.parent_id, title=body.title
    )
    return AttachmentPageOut(page=await page_out(session, actor, page), truncated=truncated)
