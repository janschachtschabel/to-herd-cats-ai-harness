"""The administration's mailboxes (plan M11 decision 3, `mail.manage`): that they exist
(ownership, host, state; a person's address never), never their mail; disconnecting
one revokes it without reading it, audited `by_admin`. Content routes: `COUNTED`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.mail.mailboxes import MailboxService
from app.modules.mail.schemas import MailboxAdminOut

admin = APIRouter(prefix="/admin/mailboxes", tags=["mail"])


@admin.get("", response_model=Page[MailboxAdminOut])
async def list_all_mailboxes(
    params: Annotated[PageParams, Query()], actor: ActorDep, session: SessionDep
) -> Page[MailboxAdminOut]:
    page = await MailboxService(session).admin_list(actor, params)
    return Page[MailboxAdminOut](
        items=[MailboxAdminOut.of(b) for b in page.items], next_cursor=page.next_cursor
    )


@admin.post("/{mailbox_id}/disconnect", status_code=204)
async def admin_disconnect_mailbox(
    mailbox_id: uuid.UUID, actor: ActorDep, session: SessionDep
) -> Response:
    await MailboxService(session).admin_disconnect(actor, mailbox_id)
    return Response(status_code=204)
