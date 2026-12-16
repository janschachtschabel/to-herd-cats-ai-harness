"""SQL of the mail intake (plan M11 decision 17, task 15b): what a team mailbox already
took, which of its tickets a reply answers, its own sent mail, and what it wrote in
the last hour. One organisation's rows; read after the mailbox's row is locked (M11's lock
order 4: mailbox → ticket → `mail_ref`)."""

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import PrincipalType
from app.modules.mail.draft_models import DraftState, MailDraft
from app.modules.mail.ref_models import MailRef
from app.modules.messaging.models import Conversation, ConversationKind, Message, MessageKind
from app.modules.tickets.models import WorkItem

# A draft whose mail may have gone out: its copy coming back is the mailbox's own.
_GONE_OUT = (DraftState.SENT.value, DraftState.UNKNOWN.value, DraftState.SENDING.value)


class IntakeRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def taken(self, mailbox_id: uuid.UUID, digest: str) -> list[MailRef]:
        """The refs that say the mailbox took the mail of `digest`: a ticket (the intake's
        or a person's) or a mail message the intake posted (a person's copy into a
        thread is no intake: the mail is still taken)."""
        intake_message = (
            select(Message.id)
            .where(Message.id == MailRef.message_id_row, Message.kind == MessageKind.MAIL)
            .exists()
        )
        stmt = select(MailRef).where(
            MailRef.org_id == self.org_id,
            MailRef.mailbox_id == mailbox_id,
            MailRef.message_id_hash == digest,
            or_(MailRef.ticket_id.is_not(None), intake_message),
        )
        return list(await self.session.scalars(stmt.order_by(MailRef.id)))

    async def tickets_by_hash(
        self, mailbox_id: uuid.UUID, space_id: uuid.UUID, digests: Sequence[str]
    ) -> dict[str, uuid.UUID]:
        """The tickets of `space_id` the mailbox took the mails of `digests` into (hash →
        ticket): a ticket made of the mail, or the ticket whose thread a reply of the
        intake (or a person's copy) was posted into (review M11b MB-1: a ref with
        `message_id_row` resolves through its message's conversation). A ticket of
        another space is none of them (R15b-4)."""
        if not digests:
            return {}
        wanted = (
            MailRef.org_id == self.org_id,
            MailRef.mailbox_id == mailbox_id,
            MailRef.message_id_hash.in_(list(digests)),
            WorkItem.space_id == space_id,
        )
        made = (
            select(MailRef.message_id_hash, WorkItem.id)
            .join(WorkItem, WorkItem.id == MailRef.ticket_id)
            .where(*wanted)
        )
        posted = (
            select(MailRef.message_id_hash, WorkItem.id)
            .join(Message, Message.id == MailRef.message_id_row)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .join(WorkItem, WorkItem.id == Conversation.work_item_id)
            .where(*wanted, Conversation.kind == ConversationKind.THREAD_TICKET.value)
        )
        found: dict[str, uuid.UUID] = {}
        for digest, ticket in await self.session.execute(made.union_all(posted)):
            found.setdefault(digest, ticket)
        return found

    async def tickets_by_draft(
        self, mailbox_id: uuid.UUID, space_id: uuid.UUID, message_ids: Sequence[str]
    ) -> dict[str, uuid.UUID]:
        """The tickets of `space_id` whose replies (drafts of this mailbox sent from a
        ticket) carried `message_ids` (Message-ID → ticket)."""
        if not message_ids:
            return {}
        stmt = (
            select(MailDraft.message_id, MailRef.ticket_id)
            .join(MailRef, MailRef.id == MailDraft.mail_ref_id)
            .join(WorkItem, WorkItem.id == MailRef.ticket_id)
            .where(
                MailDraft.org_id == self.org_id,
                MailDraft.mailbox_id == mailbox_id,
                MailDraft.message_id.in_(list(message_ids)),
                WorkItem.space_id == space_id,
            )
        )
        return {mid: ticket for mid, ticket in await self.session.execute(stmt) if ticket}

    async def sent_from(self, mailbox_id: uuid.UUID, message_id: str) -> bool:
        """Whether a draft of the mailbox that may have gone out carries `message_id`."""
        stmt = select(MailDraft.id).where(
            MailDraft.org_id == self.org_id,
            MailDraft.mailbox_id == mailbox_id,
            MailDraft.message_id == message_id,
            MailDraft.state.in_(_GONE_OUT),
        )
        return await self.session.scalar(stmt.limit(1)) is not None

    async def written_since(self, mailbox_id: uuid.UUID, since: datetime) -> int:
        """What the intake wrote of the mailbox's mail since `since` (review R15b-1): its
        tickets (reported by the system) and the mail messages it posted as replies,
        each counted by its ref (`ix_mail_ref_mailbox_id_created_at` and
        `…_created_at_message`)."""
        tickets = (
            select(func.count())
            .select_from(MailRef)
            .join(WorkItem, WorkItem.id == MailRef.ticket_id)
            .where(
                MailRef.org_id == self.org_id,
                MailRef.mailbox_id == mailbox_id,
                MailRef.ticket_id.is_not(None),
                MailRef.created_at >= since,
                WorkItem.reporter_type == PrincipalType.SYSTEM.value,
            )
            .scalar_subquery()
        )
        replies = (
            select(func.count())
            .select_from(MailRef)
            .join(Message, Message.id == MailRef.message_id_row)
            .where(
                MailRef.org_id == self.org_id,
                MailRef.mailbox_id == mailbox_id,
                MailRef.message_id_row.is_not(None),
                MailRef.created_at >= since,
                Message.kind == MessageKind.MAIL,
            )
            .scalar_subquery()
        )
        return int(await self.session.scalar(select(tickets + replies)) or 0)
