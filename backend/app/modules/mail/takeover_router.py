"""Taking a mail over (plan M11 decision 16, task 14): as a ticket in a space, into a
thread, and a ticket's refs. Answers are `Cache-Control: no-store`. `COUNTED`
(`web/public.py`)."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Response
from pydantic import BaseModel, ConfigDict

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.mail import remote_ids
from app.modules.mail.ref_models import MailRef
from app.modules.mail.takeover import Ref, TakeoverService
from app.modules.tickets.models import ticket_key

mailbox_takeover = APIRouter(prefix="/mailboxes/{mailbox_id}/messages/{remote_id}", tags=["mail"])
ticket_refs = APIRouter(prefix="/tickets/{number}", tags=["mail"])

NO_STORE = "no-store"


class TakeTicketIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    space_id: uuid.UUID


class TakeThreadIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: uuid.UUID
    thread_root_id: uuid.UUID | None = None  # a reply in that message's thread


class MailRefOut(BaseModel):
    """A mail taken over. `can_open`: she reads its mailbox now, and only then are
    `mailbox_id` and `remote_id` named (the inbox's routes open the original)."""

    id: uuid.UUID
    kind: Literal["ticket", "message"]
    space_id: uuid.UUID
    can_open: bool
    mailbox_id: uuid.UUID | None
    remote_id: str | None
    created_at: datetime

    @classmethod
    def of(cls, row: MailRef, can_open: bool) -> "MailRefOut":
        return cls(
            id=row.id,
            kind="ticket" if row.ticket_id is not None else "message",
            space_id=row.space_id,
            can_open=can_open,
            mailbox_id=row.mailbox_id if can_open else None,
            remote_id=row.remote_id if can_open else None,
            created_at=row.created_at,
        )


class TakenOut(BaseModel):
    """What was made: a ticket (`ticket_number`, `ticket_key`) or a message
    (`message_id` in `conversation_id`)."""

    ref: MailRefOut
    ticket_number: int | None = None
    ticket_key: str | None = None
    message_id: uuid.UUID | None = None
    conversation_id: uuid.UUID | None = None


@mailbox_takeover.post("/ticket", response_model=TakenOut, status_code=201)
async def take_as_ticket(
    mailbox_id: uuid.UUID,
    remote_id: str,
    body: TakeTicketIn,
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> TakenOut:
    """A ticket in `space_id` (`ticket.create`) from a mail she reads; 409
    `mail.already_taken` when the mailbox made one of it before."""
    remote_id = remote_ids.any_form(remote_id)
    view, ref = await TakeoverService(session).as_ticket(
        actor, mailbox_id, remote_id, body.space_id
    )
    response.headers["Cache-Control"] = NO_STORE
    number = view.ticket.number
    return TakenOut(
        ref=MailRefOut.of(ref, True), ticket_number=number, ticket_key=ticket_key(number)
    )


@mailbox_takeover.post("/thread", response_model=TakenOut, status_code=201)
async def take_into_thread(
    mailbox_id: uuid.UUID,
    remote_id: str,
    body: TakeThreadIn,
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> TakenOut:
    """Her message with the mail's text in a conversation of a space she writes in."""
    remote_id = remote_ids.any_form(remote_id)
    message, ref = await TakeoverService(session).into_thread(
        actor, mailbox_id, remote_id, body.conversation_id, body.thread_root_id
    )
    response.headers["Cache-Control"] = NO_STORE
    return TakenOut(
        ref=MailRefOut.of(ref, True),
        message_id=message.id,
        conversation_id=message.conversation_id,
    )


@ticket_refs.get("/mail-refs", response_model=Page[MailRefOut])
async def list_mail_refs(
    number: int,
    params: Annotated[PageParams, Query()],
    response: Response,
    actor: ActorDep,
    session: SessionDep,
) -> Page[MailRefOut]:
    """The mails a ticket was made from, oldest first, for whoever reads the ticket."""
    page = await TakeoverService(session).refs_of(actor, number, params)
    response.headers["Cache-Control"] = NO_STORE
    return Page[MailRefOut](items=[_out(ref) for ref in page.items], next_cursor=page.next_cursor)


def _out(ref: Ref) -> MailRefOut:
    return MailRefOut.of(ref.row, ref.can_open)
