"""Proofs of the module review M11b (e-mail, plan M11 tasks 8 to 16): what the pieces
do together. Each test fails on the reviewed code and should pass once fixed."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messaging.models import Conversation, Message, MessageKind
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_mail_loop import T0, Intake, incoming, intake, tickets
from tests.factories_spaces import MakeSpace
from tests.factories_takeover import (
    _mail_stubs,
    into_thread,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)
from tests.factories_tickets import new_ticket
from tests.ticket_thread_helpers import ticket_thread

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


async def test_a_reply_never_follows_a_mail_copied_into_a_ticket_thread_of_another_space(
    people: People, intake: Intake, session: AsyncSession, make_space: MakeSpace
) -> None:
    """MB-1's fix keeps R15b-4: Bob copies mail 1 into the thread of a ticket in another
    space by hand (it came before the intake was switched on); mail 2 answers it, and
    the intake of „Post“ posts nothing there."""
    other = await make_space(
        SpaceKind.TEAM, "Anderswo", members=[(people.users["bob"], SpaceRole.EDITOR)]
    )
    elsewhere = await new_ticket(people.bob, other.id, "Anderswo")
    thread = await ticket_thread(people.bob, elsewhere)
    remote = intake.put(incoming(1, subject="Frage"), at=T0 - timedelta(minutes=5))
    r = await into_thread(people.bob, intake.taking.box, remote, thread["id"])
    assert r.status_code == 201, r.text
    intake.put(incoming(2, subject="Re: Frage", in_reply_to="<in-1@example.test>"))
    assert await intake.round(session) == ["ticket"]
    assert await _thread_mails(session, elsewhere["id"]) == []
