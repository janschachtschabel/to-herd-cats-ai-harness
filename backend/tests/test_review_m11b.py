"""Proofs of the module review M11b (e-mail, plan M11 tasks 8 to 16): what the pieces
do together. Each test fails on the reviewed code and should pass once fixed."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messaging.models import Conversation, Message, MessageKind
from tests.factories_dms import People
from tests.factories_mail_loop import Intake, incoming, intake, tickets
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)

__all__ = ["_mail_stubs", "intake", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]


async def _thread_mails(session: AsyncSession, ticket_id: object) -> list[Message]:
    stmt = (
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.work_item_id == ticket_id, Message.kind == MessageKind.MAIL)
        .order_by(Message.id)
    )
    return list(await session.scalars(stmt))


async def test_a_reply_to_a_mail_the_intake_posted_into_a_thread_lands_in_that_thread(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    """MB-1 (decision 17: an answer to a mail the mailbox already took goes into that
    ticket's thread): mail 2 answers mail 1 and is posted into its ticket's thread, its
    `mail_ref` kept; mail 3 answers mail 2 and names nothing else (`In-Reply-To` alone,
    as clients without `References` send it, or a chain whose first id fell out of the
    last 20). It belongs to the same conversation, not to a new ticket."""
    intake.put(incoming(1, subject="Frage"))
    assert await intake.round(session) == ["ticket"]
    intake.put(incoming(2, subject="Re: Frage", in_reply_to="<in-1@example.test>"))
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["reply"]
    intake.put(incoming(3, subject="Re: Frage", in_reply_to="<in-2@example.test>"))
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["reply"]
    (made,) = await tickets(session, intake.taking.space.id)
    assert len(await _thread_mails(session, made.id)) == 2
