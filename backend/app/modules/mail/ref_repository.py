"""SQL of mails taken over (`mail_ref`, plan M11 task 14): one organisation's rows; the
ticket a mailbox made of a mail (by its identity's hash), a ticket's refs oldest first,
and whether a ticket or a message came from a mail (`from_outside_*`, task 18's hooks).
Rows are written after the mailbox's row and the ticket's (M11's lock order 4)."""

import uuid
from collections.abc import Collection

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.ref_models import MailRef
from app.modules.tickets.models import WorkItem


class RefRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def add(self, ref: MailRef) -> MailRef:
        self.session.add(ref)
        await self.session.flush()
        return ref

    async def get(self, ref_id: uuid.UUID) -> MailRef | None:
        return await self.session.scalar(
            select(MailRef).where(MailRef.org_id == self.org_id, MailRef.id == ref_id)
        )

    async def ticket_of(self, mailbox_id: uuid.UUID, message_id_hash: str) -> MailRef | None:
        """The ref of the ticket the mailbox made of the mail, if any."""
        return await self.session.scalar(
            select(MailRef).where(
                MailRef.org_id == self.org_id,
                MailRef.mailbox_id == mailbox_id,
                MailRef.message_id_hash == message_id_hash,
                MailRef.ticket_id.is_not(None),
            )
        )

    async def ticket_of_ref(self, ref_id: uuid.UUID) -> tuple[int, uuid.UUID] | None:
        """The number and space of the ticket the ref belongs to, if it is a ticket's."""
        stmt = (
            select(WorkItem.number, WorkItem.space_id)
            .join(MailRef, MailRef.ticket_id == WorkItem.id)
            .where(MailRef.org_id == self.org_id, MailRef.id == ref_id)
        )
        found = (await self.session.execute(stmt)).first()
        return None if found is None else (int(found[0]), found[1])

    async def of_ticket(
        self, ticket_id: uuid.UUID, after: uuid.UUID | None, limit: int
    ) -> list[MailRef]:
        stmt = select(MailRef).where(MailRef.org_id == self.org_id, MailRef.ticket_id == ticket_id)
        if after is not None:
            stmt = stmt.where(MailRef.id > after)
        return list(await self.session.scalars(stmt.order_by(MailRef.id).limit(limit)))


async def ticket_from_outside(session: AsyncSession, ticket_id: uuid.UUID) -> bool:
    return bool(await session.scalar(select(exists().where(MailRef.ticket_id == ticket_id))))


async def message_from_outside(session: AsyncSession, message_id: uuid.UUID) -> bool:
    return bool(await session.scalar(select(exists().where(MailRef.message_id_row == message_id))))


async def tickets_from_outside(
    session: AsyncSession, org_id: uuid.UUID, ticket_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """Those of the tickets with a `mail_ref` (task 18's outside mark)."""
    stmt = select(MailRef.ticket_id).where(
        MailRef.org_id == org_id, MailRef.ticket_id.in_(list(ticket_ids))
    )
    return {found for found in (await session.scalars(stmt.distinct())).all() if found}


async def messages_from_outside(
    session: AsyncSession, org_id: uuid.UUID, message_ids: Collection[uuid.UUID]
) -> set[uuid.UUID]:
    """Those of the messages with a `mail_ref` (a mail taken into a thread by hand, or an
    intake's reply)."""
    stmt = select(MailRef.message_id_row).where(
        MailRef.org_id == org_id, MailRef.message_id_row.in_(list(message_ids))
    )
    return {found for found in (await session.scalars(stmt.distinct())).all() if found}
