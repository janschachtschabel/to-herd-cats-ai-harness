"""Proofs of the review of M11 Task 15b (the mail intake of team mailboxes); each test
states what should hold and fails at 19796c6."""

from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import intake as intake_module
from app.modules.mail.provider import Throttled
from app.modules.messaging.models import Conversation, Message, MessageKind
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_mail_loop import Hooked, Intake, incoming, intake, mailbox, tickets
from tests.factories_spaces import MakeSpace
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    take_ticket,
    taking,
)

__all__ = [
    "_mail_stubs",
    "intake",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "secret_key",
    "taking",
]


async def _mails(session: AsyncSession, ticket_id: object) -> list[Message]:
    stmt = (
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.work_item_id == ticket_id, Message.kind == MessageKind.MAIL)
    )
    return list(await session.scalars(stmt))


async def _titles(session: AsyncSession, made: Intake) -> list[str]:
    return [t.title for t in await tickets(session, made.taking.space.id)]


async def test_r15b_1_a_flood_of_replies_stops_at_the_hourly_cap(
    intake: Intake, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The cap bounds what one sender makes the intake write in an hour; a mail that
    names a taken mail in `In-Reply-To` (the sender writes that header) passes it."""
    monkeypatch.setattr(intake_module, "HOURLY", 3)
    intake.put(incoming(1))
    assert await intake.round(session) == ["ticket"]
    for n in range(2, 22):
        intake.put(incoming(n, in_reply_to="<in-1@example.test>"))
    intake.clock.advance(timedelta(minutes=10))
    counted = await intake.round(session)
    (made,) = await tickets(session, intake.taking.space.id)
    assert counted.count("reply") <= 3, counted
    assert len(await _mails(session, made.id)) <= 3


async def test_r15b_2_a_mail_without_a_message_id_is_taken_once_across_a_uidvalidity_change(
    intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1, message_id=None))
    assert await intake.round(session) == ["ticket"]
    state = intake.taking.box.imap.state.box
    state.mails = {uid + 100: m for uid, m in state.mails.items()}
    state.validity = 9
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["duplicate"]
    assert await _titles(session, intake) == ["Anfrage 1"]


async def test_r15b_3_a_throttled_fetch_never_skips_the_mail(
    intake: Intake, session: AsyncSession
) -> None:
    """The provider asking to wait says nothing about the mail: it is still taken once
    the provider answers again."""
    intake.put(incoming(1))
    left = [3]

    async def fetching(remote_id: str) -> None:
        if left[0]:
            left[0] -= 1
            raise Throttled(60)

    hooked = Hooked(fetch=fetching)
    for _ in range(3):
        assert await intake.round(session, providers=hooked.providers) == ["throttled"]
        intake.clock.advance(timedelta(minutes=10))
    counted = await intake.round(session, providers=hooked.providers)
    assert counted == ["ticket"], counted
    assert await _titles(session, intake) == ["Anfrage 1"]


async def test_r15b_4_a_reply_never_follows_a_take_over_into_another_space(
    people: People, intake: Intake, session: AsyncSession, make_space: MakeSpace
) -> None:
    """Bob (editor of „Post“) copies one mail into a ticket of another space. The
    intake, switched on for „Post“, must not post later mail of the mailbox there."""
    users = people.users
    other = await make_space(
        SpaceKind.TEAM,
        "Anderswo",
        members=[(users["bob"], SpaceRole.EDITOR), (users["gast"], SpaceRole.VIEWER)],
    )
    remote = intake.put(incoming(1))
    taken = await take_ticket(people.bob, intake.taking.box, remote, other.id)
    intake.put(incoming(2, body="Nur fuer Post", in_reply_to="<in-1@example.test>"))
    await intake.round(session)
    (elsewhere,) = await tickets(session, other.id)
    assert elsewhere.number == taken["ticket_number"]
    assert await _mails(session, elsewhere.id) == []


async def test_r15b_5_a_new_mail_reusing_a_message_id_after_a_uidvalidity_change_is_taken(
    intake: Intake, session: AsyncSession
) -> None:
    """The ruling on R14: never dropped for a Message-ID its sender chose."""
    intake.put(incoming(1))
    assert await intake.round(session) == ["ticket"]
    state = intake.taking.box.imap.state.box
    state.mails = {uid + 100: m for uid, m in state.mails.items()}
    state.validity = 9
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["duplicate"]
    intake.clock.advance(timedelta(minutes=10))
    intake.put(
        incoming(2, subject="Neu", message_id="<in-1@example.test>"),
        at=intake.clock.now(),
    )
    assert await intake.round(session) == ["id_reused"]
    assert await _titles(session, intake) == ["Anfrage 1", "Neu"]
    assert (await mailbox(session, intake.box_id)).stuck_tries == 0
