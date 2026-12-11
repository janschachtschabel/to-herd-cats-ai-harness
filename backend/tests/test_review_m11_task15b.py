"""Proofs of the review of M11 Task 15b (the mail intake of team mailboxes); each test
states what should hold and fails at 19796c6."""

from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DataError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import intake as intake_module
from app.modules.mail import notifications
from app.modules.mail.models import Mailbox
from app.modules.mail.provider import Throttled
from app.modules.messaging.models import Conversation, Message, MessageKind
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_mail_loop import Hooked, Intake, incoming, intake, mailbox, tickets
from tests.factories_mailboxes import of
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
    # fix wave (ruling R15b-5): a mail of another UIDVALIDITY is new only when it
    # arrived after the ref was made plus an hour's margin (mail 1 is dated 09:00 at a
    # clock of 08:00, so the new one comes after 10:00)
    intake.clock.advance(timedelta(hours=2, minutes=10))
    intake.put(
        incoming(2, subject="Neu", message_id="<in-1@example.test>"),
        at=intake.clock.now(),
    )
    assert await intake.round(session) == ["id_reused"]
    assert await _titles(session, intake) == ["Anfrage 1", "Neu"]
    assert (await mailbox(session, intake.box_id)).stuck_tries == 0


async def test_r15b_7_two_mails_that_fail_never_hold_the_rest_up(
    intake: Intake, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One mail that fails is skipped after three tries; two in one batch must be too."""
    real = intake_module.create_from_outside

    async def refusing(session: AsyncSession, *args: object, title: str, **kw: object) -> object:
        if title.startswith("Kaputt"):
            raise DataError("INSERT", None, Exception("refused"))
        return await real(session, *args, title=title, **kw)  # type: ignore[arg-type]

    monkeypatch.setattr(intake_module, "create_from_outside", refusing)
    intake.put(incoming(1, subject="Kaputt 1"))
    intake.put(incoming(2, subject="Kaputt 2"))
    intake.put(incoming(3, subject="Gut"))
    for _ in range(40):
        await intake.round(session)
    assert await _titles(session, intake) == ["Gut"]


async def test_r15b_8_reading_the_inbox_never_tells_the_moderators_of_the_cap_again(
    people: People, intake: Intake, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """„Die Moderierenden werden einmal benachrichtigt“: also when somebody reads the
    flooded inbox between two polls (any answered call clears `last_code`, by which the
    poll knows it told them; the test's one transaction hides the renewed row, so the
    calls are counted, as `test_a_flood_stops_at_the_hourly_cap_and_loses_nothing` does)."""
    monkeypatch.setattr(intake_module, "HOURLY", 2)
    told: list[str] = []
    real = notifications.paused

    async def paused(session: AsyncSession, box: Mailbox, code: str) -> int:
        told.append(code)
        return await real(session, box, code)

    monkeypatch.setattr(notifications, "paused", paused)
    for n in range(1, 6):
        intake.put(incoming(n))
    assert await intake.round(session) == ["ticket", "ticket", "limited"]
    r = await people.alice.get(f"{of(intake.box_id)}/messages")
    assert r.status_code == 200, r.text
    intake.clock.advance(timedelta(minutes=10))
    assert (await intake.round(session))[-1] == "limited"
    assert (await mailbox(session, intake.box_id)).last_code == "mail.intake_limited"
    assert told == ["mail.intake_limited"]


async def test_r15b_9_a_moderators_change_is_polled_at_once_despite_a_dead_workers_lease(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    """A change makes the mailbox due now (`intake_switch.due_again`); the lease of a
    worker that died keeps it from every claim for up to ten minutes all the same (the
    calendar's presses let such a lease go: review M10c-B-1)."""
    intake.put(incoming(1))
    box = await mailbox(session, intake.box_id)
    box.leased_until = intake.clock.now() + timedelta(minutes=9)  # its worker is gone
    await session.flush()
    for on in (False, True):
        box = await mailbox(session, intake.box_id)
        r = await people.alice.patch(of(intake.box_id), json={"version": box.version, "intake": on})
        assert r.status_code == 200, r.text
    intake.clock.advance(timedelta(seconds=30))
    intake.put(incoming(2), at=intake.clock.now())
    # fix wave: mail 1 is dated 09:00, after the switch on again at 08:00, so it is
    # taken too (the proof expected one ticket)
    assert await intake.round(session) == ["ticket", "ticket"]
