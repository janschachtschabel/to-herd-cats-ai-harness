"""Reading a mailbox's inbox (plan M11 task 12): `GET /api/mailboxes/{id}/messages`,
`…/messages/search?q=`, `…/messages/{remote_id}` and
`…/messages/{remote_id}/attachments/{index}`. A remote id and an index are judged in
their fixed forms here, before anything else (404 `mail.not_found`); every answer is
`Cache-Control: no-store`. The service ends its transaction before the provider is
asked (I5). `COUNTED` (`web/public.py`)."""

import uuid
from collections.abc import AsyncIterator
from typing import Annotated, Any

from fastapi import APIRouter, Query, Response
from fastapi.responses import StreamingResponse

from app.core.downloads import content_disposition, file_chunks
from app.core.pagination import PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.mail import remote_ids
from app.modules.mail.attachments import Download
from app.modules.mail.inbox import InboxService, MailPage
from app.modules.mail.inbox_schemas import ListedMailOut, MailOut, MailPageOut

inbox = APIRouter(prefix="/mailboxes/{mailbox_id}/messages", tags=["mail"])

NO_STORE = "no-store"
_DOWNLOAD: dict[int | str, dict[str, Any]] = {
    200: {
        "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}
    }
}


def _page(page: MailPage, response: Response) -> MailPageOut:
    response.headers["Cache-Control"] = NO_STORE
    return MailPageOut(
        items=[ListedMailOut.of(item) for item in page.items], next_cursor=page.next_cursor
    )


@inbox.get("", response_model=MailPageOut)
async def list_mails(
    mailbox_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> MailPageOut:
    """The inbox, newest first, at most 50 a page (asked at the provider each time)."""
    return _page(await InboxService(session).list(actor, mailbox_id, params), response)


@inbox.get("/search", response_model=MailPageOut)
async def search_mails(
    mailbox_id: uuid.UUID,
    q: Annotated[str, Query(min_length=1, max_length=200)],
    params: Annotated[PageParams, Query()],
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> MailPageOut:
    """Mails of the last 365 days holding `q` (plain text, no operators)."""
    return _page(await InboxService(session).search(actor, mailbox_id, q, params), response)


@inbox.get("/{remote_id}", response_model=MailOut)
async def read_mail(
    mailbox_id: uuid.UUID, remote_id: str, response: Response, actor: ActorDep, session: SessionDep
) -> MailOut:
    """One mail as text (never markup): `truncated` when only its start was read."""
    remote_id = remote_ids.any_form(remote_id)
    mail = await InboxService(session).read(actor, mailbox_id, remote_id)
    response.headers["Cache-Control"] = NO_STORE
    return MailOut.of(remote_id, mail)


@inbox.get(
    "/{remote_id}/attachments/{index}", response_class=StreamingResponse, responses=_DOWNLOAD
)
async def download_attachment(
    mailbox_id: uuid.UUID, remote_id: str, index: str, actor: ActorDep, session: SessionDep
) -> StreamingResponse:
    """One attachment, always as a download, scanned first when a scanner is set."""
    remote_id = remote_ids.any_form(remote_id)
    number = remote_ids.attachment(index)
    found = await InboxService(session).attachment(actor, mailbox_id, remote_id, number)
    headers = {
        "Content-Disposition": content_disposition("attachment", found.filename),
        "Content-Length": str(found.size),
        "X-Content-Type-Options": "nosniff",
        "Cache-Control": NO_STORE,
    }
    return StreamingResponse(
        _streamed(found), media_type="application/octet-stream", headers=headers
    )


async def _streamed(found: Download) -> AsyncIterator[bytes]:
    """The file's chunks; the person's open download is given back when the stream ends
    or the client leaves (review M11 R12-2)."""
    try:
        async for chunk in file_chunks(found.file):
            yield chunk
    finally:
        found.release()
