"""The intake of a team mailbox (plan M11 decision 17, task 15b): every new mail since
the switch becomes one ticket reported by the system; replies land in their ticket's
thread; the mailbox's own mail is passed over; nothing is taken twice or lost."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.principal import PrincipalType
from app.modules.mail.ref_models import MailRef
from app.modules.messaging.models import Conversation, Message, MessageKind
from tests.factories_dms import People
from tests.factories_drafts import draft_row, make_draft, reply_url, send, sent_messages
from tests.factories_inbox import Inboxed
from tests.factories_mail import USER
from tests.factories_mail_loop import (
    ARRIVED,
    T0,
    Intake,
    incoming,
    intake,
    mailbox,
    tickets,
)
from tests.factories_mailboxes import connect_imap
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    take_ticket,
    taking,
)
from tests.factories_writing import events

MIB = 1024 * 1024

__all__ = [
    "_mail_stubs",
    "intake",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "secret_key",
    "taking",
]


async def test_every_mail_becomes_exactly_one_ticket(intake: Intake, session: AsyncSession) -> None:
    for n in (1, 2, 3):
        intake.put(incoming(n))
    assert await intake.round(session) == ["ticket", "ticket", "ticket"]
    made = await tickets(session, intake.taking.space.id)
    assert [t.title for t in made] == ["Anfrage 1", "Anfrage 2", "Anfrage 3"]
    assert all(t.reporter_type == PrincipalType.SYSTEM for t in made)
    assert "Hallo" in made[0].description_md
    box = await mailbox(session, intake.box_id)
    assert box.poll_cursor is not None and box.last_polled_at == T0
    assert box.leased_until is None and box.next_poll_at is not None
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == []  # nothing new
    assert len(await tickets(session, intake.taking.space.id)) == 3
    told = await events(session, "mail.received")  # for event rules: the ticket's id only
    assert [e.payload for e in told] == [{"ticket_id": str(t.id)} for t in made]
    assert {e.space_id for e in told} == {intake.taking.space.id}
    refs = list(await session.scalars(select(MailRef)))
    assert len(refs) == 3 and all(r.ticket_id is not None for r in refs)


async def _thread_mails(session: AsyncSession, ticket_id: object) -> list[Message]:
    stmt = (
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.work_item_id == ticket_id, Message.kind == MessageKind.MAIL)
        .order_by(Message.created_at)
    )
    return list(await session.scalars(stmt))


async def test_the_tickets_of_intake_are_read_by_every_reader_of_the_space(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    """J8: the intake makes a team mailbox's mail readable to every reader of the space;
    Carol reads no mail of the mailbox, but its tickets."""
    intake.put(incoming(1, subject="Reklamation"))
    await intake.round(session)
    (made,) = await tickets(session, intake.taking.space.id)
    r = await people.carol.get(f"/api/tickets/{made.number}")
    assert r.status_code == 200 and r.json()["title"] == "Reklamation"
    assert r.json()["reporter"]["type"] == "system"
    r = await people.carol.get(f"/api/mailboxes/{intake.box_id}/messages")
    assert r.status_code == 404


async def test_nothing_from_before_switching_intake_on_is_taken(
    intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1), at=T0 - timedelta(minutes=5))
    intake.put(incoming(2), at=T0 - timedelta(days=3))
    intake.put(incoming(3), at=ARRIVED)
    assert await intake.round(session) == ["ticket"]
    assert [t.title for t in await tickets(session, intake.taking.space.id)] == ["Anfrage 3"]


async def test_a_reply_lands_in_its_tickets_thread_not_in_a_new_ticket(
    intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1))
    await intake.round(session)
    intake.put(incoming(2, subject="Re: Anfrage 1", in_reply_to="<in-1@example.test>"))
    intake.put(incoming(3, subject="Re: Re", references="<x@elsewhere.test> <in-1@example.test>"))
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["reply", "reply"]
    (made,) = await tickets(session, intake.taking.space.id)
    posted = await _thread_mails(session, made.id)
    assert len(posted) == 2 and posted[0].author_type == PrincipalType.SYSTEM
    assert "Re: Anfrage 1" in posted[0].body_md and posted[0].body_md.rstrip().endswith("```")
    refs = list(await session.scalars(select(MailRef).where(MailRef.message_id_row.is_not(None))))
    assert {r.message_id_row for r in refs} == {m.id for m in posted}


async def test_a_reply_to_a_draft_sent_from_a_ticket_lands_in_that_thread(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    remote = intake.put(incoming(1, subject="Frage"))
    taken = await take_ticket(people.bob, intake.taking.box, remote, intake.taking.space.id)
    r = await people.bob.post(
        reply_url(intake.box_id, remote), json={"mail_ref_id": taken["ref"]["id"]}
    )
    assert r.status_code == 201, r.text
    draft = await draft_row(session, r.json()["id"])
    assert draft is not None
    intake.put(incoming(2, subject="Re: Frage", in_reply_to=draft.message_id))
    assert await intake.round(session) == ["duplicate", "reply"]
    (made,) = await tickets(session, intake.taking.space.id)
    assert made.number == taken["ticket_number"]
    assert len(await _thread_mails(session, made.id)) == 1


async def test_a_reply_to_another_mailboxs_ticket_is_a_new_ticket(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    other = await connect_imap(
        people.alice, intake.taking.box.stubs, space_id=intake.taking.space.id
    )
    # The same server: the other mailbox's ticket of mail 1 (by hand)
    remote = intake.put(incoming(1), at=T0 - timedelta(hours=1))
    other_box = Inboxed(intake.taking.box.stubs, other)
    await take_ticket(people.alice, other_box, remote, intake.taking.space.id)
    intake.put(incoming(2, in_reply_to="<in-1@example.test>"))
    assert await intake.round(session) == ["ticket"]
    assert len(await tickets(session, intake.taking.space.id)) == 2


async def test_the_mailboxs_own_sent_mail_is_passed_over(
    people: People, intake: Intake, session: AsyncSession
) -> None:
    made = await make_draft(people.bob, intake.box_id, subject="Angebot")
    sent = await send(people.bob, made)
    assert sent["state"] == "sent"
    draft = await draft_row(session, made["id"])
    assert draft is not None
    own = incoming(1, sender=f"Post <{USER}>", message_id=draft.message_id, subject="Angebot")
    intake.put(own)
    forged = incoming(2, sender="Fremd <fremd@example.test>", message_id=draft.message_id)
    intake.put(forged)  # another sender with that id: no own mail of the mailbox
    assert await intake.round(session) == ["own", "ticket"]
    assert sent_messages(intake.taking.box) and len(sent_messages(intake.taking.box)) == 1


async def test_a_mail_without_a_message_id_is_taken_once(
    intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1, message_id=None))
    intake.put(incoming(2, message_id=None))
    assert await intake.round(session) == ["ticket", "ticket"]
    box = await mailbox(session, intake.box_id)
    box.poll_cursor = None  # the cursor forgotten: the same mails read again
    await session.flush()
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["duplicate", "duplicate"]
    assert len(await tickets(session, intake.taking.space.id)) == 2


async def test_a_mail_reusing_a_taken_message_id_is_a_ticket_of_its_own(
    intake: Intake, session: AsyncSession
) -> None:
    """Ruling on review R14: a sender who knows a taken Message-ID cannot keep another
    mail from becoming a ticket; it is keyed by its remote id and counted."""
    intake.put(incoming(1, subject="Echt"))
    intake.put(incoming(2, subject="Falsch", message_id="<in-1@example.test>"))
    assert await intake.round(session) == ["ticket", "id_reused"]
    assert [t.title for t in await tickets(session, intake.taking.space.id)] == ["Echt", "Falsch"]


async def test_the_system_never_answers_a_mail(intake: Intake, session: AsyncSession) -> None:
    for n in (1, 2):
        intake.put(incoming(n))
    intake.put(incoming(3, in_reply_to="<in-1@example.test>"))
    await intake.round(session)
    assert sent_messages(intake.taking.box) == []
    smtp = intake.taking.box.stubs.smtp["tls"].state
    assert not any(b"MAIL FROM" in line for line in smtp.log)


async def test_a_mail_too_large_or_unreadable_becomes_a_ticket_that_says_so(
    intake: Intake, session: AsyncSession
) -> None:
    big = incoming(1, subject="Gross", body="x" * (MIB + 10))
    intake.put(big)
    small = get_settings().model_copy(update={"mail_max_bytes": MIB})
    assert await intake.round(session, settings=small) == ["ticket"]
    (made,) = await tickets(session, intake.taking.space.id)
    assert made.title == "Gross"
    assert "mail.too_large" in made.description_md and "xxxx" not in made.description_md


async def test_a_uidvalidity_change_takes_nothing_from_before_intake_and_nothing_twice(
    intake: Intake, session: AsyncSession
) -> None:
    intake.put(incoming(1), at=T0 - timedelta(hours=2))  # before the intake
    intake.put(incoming(2))
    assert await intake.round(session) == ["ticket"]
    state = intake.taking.box.imap.state.box
    state.mails = {uid + 100: m for uid, m in state.mails.items()}
    state.validity = 9
    intake.put(incoming(3))
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["duplicate", "ticket"]
    titles = [t.title for t in await tickets(session, intake.taking.space.id)]
    assert titles == ["Anfrage 2", "Anfrage 3"]
    assert (await mailbox(session, intake.box_id)).poll_cursor.startswith("9-")  # type: ignore[union-attr]
