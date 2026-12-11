"""Taking a mail over (plan M11 decision 16, task 14): a person makes a ticket or a
message of a thread from a mail of a mailbox she reads; a deliberate copy, its text
fenced so it never acts (`quoting.py`), its bond kept in `mail_ref`.

- `as_ticket`: `ticket.create` in the space first, then the mail read as the inbox
  reads it (`InboxService.read`: counted, `mail.read`, no transaction while the
  provider answers); then the mailbox again by its rights now and locked, the ticket,
  the ref (M11's lock order 4: mailbox → ticket → `mail_ref`). A mailbox makes one
  ticket of a mail (by its Message-ID, else its remote id): the second time is 409
  `mail.already_taken`, naming the ticket (`details.key`, `details.number`) only to
  who may read it; who loses at the unique index rolls her ticket back (a savepoint).
- `into_thread`: a conversation of a space she may write in (a DM, which belongs to no
  space, is 422 `mail.thread_invalid`), checked before the provider is asked; the
  message is hers (`MessageService.post`, no mentions), cut to a message's cap.
- `refs_of`: a ticket's refs for whoever reads the ticket (404 `ticket.not_found`
  else), oldest first; `can_open` says whether she reads the mailbox now
  (`access.may_read`); the mail's mailbox and remote id are named only then. Who
  reads the ticket without the mailbox sees only the copy.
- `ticket_ref`, `same_mail`: a reply from a ticket (`drafts.reply` with `mail_ref_id`)
  names a ref of a ticket she reads, of the mail replied to, and that mail still has
  the ref's Message-ID; the draft keeps the ref (`mail_draft.mail_ref_id`).
- `from_outside_ticket`, `from_outside_message`: whether a ticket or a message came
  from a mail (task 18 registers them as hooks).

Audited `mail.taken_over` with ids only (I1); the ticket's and message's own events
carry ids as ever."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.pagination import Page, PageParams, decode_id_cursor, id_page
from app.modules.audit.recorder import record
from app.modules.mail import access, quoting, remote_ids
from app.modules.mail import live as mail_live
from app.modules.mail.inbox import InboxService
from app.modules.mail.mailbox_rules import lock_reached
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.models import Mailbox
from app.modules.mail.ref_models import MailRef, identity_hash
from app.modules.mail.ref_repository import (
    RefRepository,
    message_from_outside,
    ticket_from_outside,
)
from app.modules.mail.repository import MailboxRepository
from app.modules.messaging.models import Conversation, Message
from app.modules.messaging.service import MessageService
from app.modules.tickets.base import readable, ticket_repository
from app.modules.tickets.models import ticket_key
from app.modules.tickets.repository import TicketView
from app.modules.tickets.service import TicketService

ALREADY_TAKEN = "mail.already_taken"
REF_NOT_FOUND = "mail.ref_not_found"
REF_MOVED = "mail.ref_moved"
THREAD_INVALID = "mail.thread_invalid"
TAKEN_OVER = "mail.taken_over"


@dataclass(frozen=True, slots=True)
class Ref:
    """A ticket's ref as its reader is shown it."""

    row: MailRef
    can_open: bool


async def from_outside_ticket(session: AsyncSession, ticket_id: uuid.UUID) -> bool:
    return await ticket_from_outside(session, ticket_id)


async def from_outside_message(session: AsyncSession, message_id: uuid.UUID) -> bool:
    return await message_from_outside(session, message_id)


async def ticket_ref(
    session: AsyncSession, actor: Actor, ref_id: uuid.UUID, mailbox_id: uuid.UUID, remote_id: str
) -> MailRef:
    """The ref of a ticket she reads that names this mail of this mailbox (a reply from
    the ticket, `drafts.reply`); anything else 404 `mail.ref_not_found`."""
    ref = await RefRepository(session, actor.org_id).get(ref_id)
    if (
        ref is None
        or ref.ticket_id is None
        or (ref.mailbox_id, ref.remote_id) != (mailbox_id, remote_id)
        or await ticket_repository(session, actor).view(ref.ticket_id) is None
    ):
        raise NotFound(code=REF_NOT_FOUND)
    return ref


def same_mail(ref: MailRef, mail: ReadMail) -> None:
    """The mail read at the ref's remote id is still the one taken over (its
    Message-ID), else 409 `mail.ref_moved` (the mailbox renumbered its mails)."""
    if mail.message_id != ref.message_id:
        raise Conflict(code=REF_MOVED)


class TakeoverService:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit

    async def as_ticket(
        self, actor: Actor, mailbox_id: uuid.UUID, remote_id: str, space_id: uuid.UUID
    ) -> tuple[TicketView, MailRef]:
        await require(self.session, actor, Action.TICKET_CREATE, space_id)
        mail = await self._read(actor, mailbox_id, remote_id)
        box = await self._held(actor, mailbox_id)
        remote_id = remote_ids.of_kind(box.kind, remote_id)
        digest = identity_hash(mail.message_id, remote_id)
        refs = RefRepository(self.session, actor.org_id)
        await self._not_taken(actor, refs, box.id, digest)
        title, description = quoting.as_ticket(mail)
        try:
            async with self.session.begin_nested():
                view = await TicketService(self.session).create(
                    actor, space_id, title=title, description_md=description
                )
                ref = await refs.add(
                    self._ref(actor, box, remote_id, mail, digest, space_id, ticket=view.ticket.id)
                )
        except IntegrityError:
            await self._not_taken(actor, refs, box.id, digest)  # the winner, named
            raise
        await self._audit(actor, ref)
        await mail_live.changed(self.session, box, actor)  # a ref written (R16-5)
        return view, ref

    async def into_thread(
        self,
        actor: Actor,
        mailbox_id: uuid.UUID,
        remote_id: str,
        conversation_id: uuid.UUID,
        thread_root_id: uuid.UUID | None,
    ) -> tuple[Message, MailRef]:
        messages = MessageService(self.session)
        space_id = (await self._writable(actor, messages, conversation_id)).space_id
        assert space_id is not None
        mail = await self._read(actor, mailbox_id, remote_id)
        box = await self._held(actor, mailbox_id)
        remote_id = remote_ids.of_kind(box.kind, remote_id)
        posted = await messages.post(
            actor, conversation_id, quoting.as_message(mail), parent_id=thread_root_id
        )
        digest = identity_hash(mail.message_id, remote_id)
        ref = await RefRepository(self.session, actor.org_id).add(
            self._ref(actor, box, remote_id, mail, digest, space_id, message=posted.message.id)
        )
        await self._audit(actor, ref)
        await mail_live.changed(self.session, box, actor)
        return posted.message, ref

    async def refs_of(self, actor: Actor, number: int, params: PageParams) -> Page[Ref]:
        ticket = await readable(self.session, actor, ticket_repository(self.session, actor), number)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await RefRepository(self.session, actor.org_id).of_ticket(
            ticket.id, after, params.limit + 1
        )
        page = id_page(rows, params.limit, lambda row: row.id)
        shown = page.items
        mailboxes = MailboxRepository(self.session, actor.org_id)
        boxes: dict[uuid.UUID, bool] = {}
        for row in shown:
            if row.mailbox_id is not None and row.mailbox_id not in boxes:
                box = await mailboxes.get(row.mailbox_id)
                boxes[row.mailbox_id] = await access.may_read(self.session, actor, box)
        items = [Ref(row, row.mailbox_id is not None and boxes[row.mailbox_id]) for row in shown]
        return Page[Ref](items=items, next_cursor=page.next_cursor)

    async def _read(self, actor: Actor, mailbox_id: uuid.UUID, remote_id: str) -> ReadMail:
        return await InboxService(self.session, self.between).read(actor, mailbox_id, remote_id)

    async def _held(self, actor: Actor, mailbox_id: uuid.UUID) -> Mailbox:
        """The mailbox by her rights now (`access.for_use`), then locked."""
        await access.for_use(self.session, actor, mailbox_id, Action.MAIL_READ)
        return await lock_reached(self.session, actor, mailbox_id)

    async def _writable(
        self, actor: Actor, messages: MessageService, conversation_id: uuid.UUID
    ) -> Conversation:
        conversation = await messages.reader.readable(actor, conversation_id)
        if conversation.space_id is None:
            raise ValidationFailed(code=THREAD_INVALID)
        await messages.reader.require_post(actor, conversation)
        return conversation

    async def _not_taken(
        self, actor: Actor, refs: RefRepository, mailbox_id: uuid.UUID, digest: str
    ) -> None:
        found = await refs.ticket_of(mailbox_id, digest)
        if found is None or found.ticket_id is None:
            return
        view = await ticket_repository(self.session, actor).view(found.ticket_id)
        details = {}
        if view is not None:
            details = {"key": ticket_key(view.ticket.number), "number": view.ticket.number}
        raise Conflict(code=ALREADY_TAKEN, details=details)

    @staticmethod
    def _ref(
        actor: Actor,
        box: Mailbox,
        remote_id: str,
        mail: ReadMail,
        digest: str,
        space_id: uuid.UUID,
        *,
        ticket: uuid.UUID | None = None,
        message: uuid.UUID | None = None,
    ) -> MailRef:
        return MailRef(
            org_id=actor.org_id,
            mailbox_id=box.id,
            remote_id=remote_id,
            message_id=mail.message_id,
            message_id_hash=digest,
            ticket_id=ticket,
            message_id_row=message,
            space_id=space_id,
        )

    async def _audit(self, actor: Actor, ref: MailRef) -> None:
        details = {
            "mailbox_id": str(ref.mailbox_id),
            "space_id": str(ref.space_id),
            "ticket_id": str(ref.ticket_id) if ref.ticket_id else None,
            "message_id": str(ref.message_id_row) if ref.message_id_row else None,
        }
        await record(self.session, actor, TAKEN_OVER, "mail_ref", ref.id, details)
