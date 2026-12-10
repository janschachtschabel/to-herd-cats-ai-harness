"""Drafts and sending (plan M11 task 13): a reply to a mail of the inbox, a new mail, a
mailbox's drafts, one draft read, changed, discarded, sent and sent again. Every
answer is `Cache-Control: no-store`; sending commits before the provider is asked and
answers the draft as the send left it (`state`). `COUNTED` (`web/public.py`)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.mail import draft_reach, remote_ids, sending
from app.modules.mail.draft_models import MailDraft
from app.modules.mail.draft_schemas import DraftChangeIn, DraftIn, DraftOut, DraftVersionIn, ReplyIn
from app.modules.mail.drafts import DraftService

mailbox_drafts = APIRouter(prefix="/mailboxes/{mailbox_id}", tags=["mail"])
drafts = APIRouter(prefix="/mail/drafts", tags=["mail"])

NO_STORE = "no-store"


def _out(draft: MailDraft, response: Response) -> DraftOut:
    response.headers["Cache-Control"] = NO_STORE
    return DraftOut.of(draft, draft_reach.CLOCK.now())


@mailbox_drafts.post("/messages/{remote_id}/reply", response_model=DraftOut, status_code=201)
async def reply_to_mail(
    mailbox_id: uuid.UUID,
    remote_id: str,
    body: ReplyIn,
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> DraftOut:
    """A draft answering the mail: to its `Reply-To` (else its sender), with `all` also
    to the others it went to; its subject and text quoted as plain text. From a ticket
    made of the mail, `mail_ref_id` names the ticket's ref, which the draft keeps."""
    remote_id = remote_ids.any_form(remote_id)
    draft = await DraftService(session).reply(
        actor, mailbox_id, remote_id, all=body.all, mail_ref_id=body.mail_ref_id
    )
    return _out(draft, response)


@mailbox_drafts.post("/drafts", response_model=DraftOut, status_code=201)
async def create_draft(
    mailbox_id: uuid.UUID, body: DraftIn, response: Response, actor: ActorDep, session: SessionDep
) -> DraftOut:
    return _out(await DraftService(session).create(actor, mailbox_id, body), response)


@mailbox_drafts.get("/drafts", response_model=Page[DraftOut])
async def list_drafts(
    mailbox_id: uuid.UUID,
    params: Annotated[PageParams, Query()],
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> Page[DraftOut]:
    """The mailbox's drafts but the discarded, newest first."""
    page = await DraftService(session).list(actor, mailbox_id, params)
    response.headers["Cache-Control"] = NO_STORE
    now = draft_reach.CLOCK.now()
    items = [DraftOut.of(d, now) for d in page.items]
    return Page[DraftOut](items=items, next_cursor=page.next_cursor)


@drafts.get("/{draft_id}", response_model=DraftOut)
async def read_draft(
    draft_id: uuid.UUID, response: Response, actor: ActorDep, session: SessionDep
) -> DraftOut:
    return _out(await DraftService(session).get(actor, draft_id), response)


@drafts.patch("/{draft_id}", response_model=DraftOut)
async def change_draft(
    draft_id: uuid.UUID,
    body: DraftChangeIn,
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> DraftOut:
    return _out(await DraftService(session).update(actor, draft_id, body), response)


@drafts.delete("/{draft_id}", status_code=204)
async def discard_draft(
    draft_id: uuid.UUID, version: Annotated[int, Query()], actor: ActorDep, session: SessionDep
) -> Response:
    await DraftService(session).discard(actor, draft_id, version)
    return Response(status_code=204)


@drafts.post("/{draft_id}/send", response_model=DraftOut)
async def send_draft(
    draft_id: uuid.UUID,
    body: DraftVersionIn,
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> DraftOut:
    """Sends this version to everyone it names or to nobody: `sent`, `failed` (nothing
    went out; `last_code`), or `unknown` (it may have gone)."""
    return _out(await sending.send(session, actor, draft_id, body.version), response)


@drafts.post("/{draft_id}/resend", response_model=DraftOut)
async def resend_draft(
    draft_id: uuid.UUID,
    body: DraftVersionIn,
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> DraftOut:
    """Sends an `unknown` or `failed` draft once more, with the same `Message-ID` (an
    unknown one may then arrive twice); never while a send is running (409
    `mail.draft_state`)."""
    return _out(await sending.resend(session, actor, draft_id, body.version), response)
