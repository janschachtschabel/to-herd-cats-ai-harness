"""What the intake makes of one new mail of a team mailbox (plan M11 decisions 17 and
18, task 15b), written as the system in the poll's transaction, the mailbox's row locked
(M11's lock order 4: mailbox → ticket → `mail_ref`).

`take(session, box, mail, listed, now=)` → `Taken`:

- `own`: the mailbox's own sent mail coming back (from its address, with the
  Message-ID of one of its drafts that may have gone out): passed over.
- `duplicate`: the mailbox took the mail already (a ticket, the intake's or a person's,
  or a mail message the intake posted; by its identity, `identity_of`), or a person
  took it as a ticket meanwhile (the unique index: her ticket wins, ours is rolled back
  in a savepoint).
- `reply`: its `In-Reply-To` or `References` name a mail this mailbox made a ticket of,
  or a reply this mailbox sent from a ticket (`mail_draft.message_id`, its
  `mail_ref_id`), and that ticket lies in the mailbox's own space (review R15b-4: a
  reply never follows a person's take-over into another space; it is a new ticket
  here): posted into that ticket's thread as a message of kind `mail`
  (`messaging/mail_messages.post_mail`; its `client_id` derived from mailbox, identity
  and thread, so a second try writes nothing), its ref kept.
- `ticket`: a new ticket in the mailbox's space, reported by the system
  (`tickets/intake.create_from_outside`), its text quoted (`quoting.as_ticket`: fenced,
  never acting), its ref kept.
- `id_reused`: a ticket too, for a mail carrying a Message-ID the mailbox already took
  from another mail (the sender chooses it; ruling on review R14): keyed by its bytes
  instead, never dropped.
- `limited`: `HOURLY` (60) tickets and replies of the mailbox's mail within the last
  hour (review R15b-1): nothing written; the poll stops there and its cursor stays
  (nothing is lost).

A mail's identity (`identity_of`): its Message-ID; a mail without one (and one reusing
a taken Message-ID) by the SHA-256 of the bytes `fetch_text` returned, which come again
whatever the provider numbers it (decision 17, review R15b-2); refs made before under
`remote:<remote_id>` (a person's take-over) still count. A mail met under another
remote id of the same Message-ID is the one taken only when it can be (`same_mail`): an
IMAP id of another UIDVALIDITY whose INTERNALDATE is unknown or not after the ref's
`created_at` plus `RENUMBERED_MARGIN` (review R15b-5); a later one is new.

The system never answers a mail (no acknowledgement: no mail loop), and nothing here
asks a provider.

A mail that became a ticket or a reply is told as `mail.received` (outbox; the ticket's
id only), for automations' event rules; an automatic reply or a bounce is not
(`ReadMail.automatic`): an agent that answers mail on its own would answer a machine that
answers it (`mailbox.agents_send`). Only a team mailbox has an intake: a person's
mail is never told to anyone (decision J3)."""

import hashlib
import uuid
from datetime import datetime, timedelta
from enum import StrEnum

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import emit
from app.modules.mail import live as mail_live
from app.modules.mail import quoting, remote_ids
from app.modules.mail.intake_repository import IntakeRepository
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.models import INTAKE_LIMITED, Mailbox, MailboxKind
from app.modules.mail.provider import Listed
from app.modules.mail.ref_models import MailRef, identity_hash
from app.modules.mail.ref_repository import RefRepository
from app.modules.messaging.mail_messages import post_mail
from app.modules.tickets.intake import create_from_outside, system_actor
from app.modules.tickets.thread_repository import TicketThreadRepository

RECEIVED = "mail.received"
HOURLY = 60
HOUR = timedelta(hours=1)
RENUMBERED_MARGIN = timedelta(hours=1)  # clocks of the server and the worker apart
LIMITED = INTAKE_LIMITED


class Taken(StrEnum):
    TICKET = "ticket"
    ID_REUSED = "id_reused"
    REPLY = "reply"
    OWN = "own"
    DUPLICATE = "duplicate"
    LIMITED = "limited"


def bytes_hash(raw: bytes) -> str:
    """The identity of a mail without a Message-ID: the SHA-256 of its fetched bytes."""
    return hashlib.sha256(raw).hexdigest()


def same_mail(kind: str, ref: MailRef, listed: Listed) -> bool:
    """`ref` (a mail of the same Message-ID) and `listed` name one mail: the same id, or
    IMAP ids of different UIDVALIDITYs (the server renumbered its mails) where the
    listed one arrived before the ref was made (its INTERNALDATE unknown or not after
    `created_at` + `RENUMBERED_MARGIN`); a later one is a new mail."""
    if ref.remote_id == listed.remote_id:
        return True
    if kind != MailboxKind.IMAP:
        return False
    try:
        if remote_ids.imap(ref.remote_id)[0] == remote_ids.imap(listed.remote_id)[0]:
            return False
    except remote_ids.InvalidRemoteId:
        return False
    return listed.date is None or listed.date <= ref.created_at + RENUMBERED_MARGIN


def client_id(mailbox_id: uuid.UUID, digest: str, conversation_id: uuid.UUID) -> uuid.UUID:
    """A mail message's idempotency key: one per mailbox, mail and thread."""
    return uuid.uuid5(mailbox_id, f"{digest}:{conversation_id}")


async def identity_of(
    repo: IntakeRepository, box: Mailbox, mail: ReadMail, listed: Listed, raw: bytes
) -> tuple[str, bool] | None:
    """The mail's key and whether its Message-ID was reused; None: taken already."""
    remote_id = listed.remote_id
    if mail.message_id:
        known = await repo.taken(box.id, identity_hash(mail.message_id, remote_id))
        if not known:
            return identity_hash(mail.message_id, remote_id), False
        if any(same_mail(box.kind, ref, listed) for ref in known):
            return None
    digest = bytes_hash(raw)
    if await repo.taken(box.id, digest) or await repo.taken(box.id, identity_hash(None, remote_id)):
        return None
    return digest, bool(mail.message_id)


async def take(
    session: AsyncSession,
    box: Mailbox,
    mail: ReadMail,
    listed: Listed,
    *,
    raw: bytes,
    now: datetime,
) -> Taken:
    """`raw`: the bytes `fetch_text` returned (the identity of a mail without a
    Message-ID)."""
    assert box.space_id is not None
    repo = IntakeRepository(session, box.org_id)
    remote_id = listed.remote_id
    if await _own(repo, box, mail):
        return Taken.OWN
    found = await identity_of(repo, box, mail, listed, raw)
    if found is None:
        return Taken.DUPLICATE
    digest, reused = found
    if await repo.written_since(box.id, now - HOUR) >= HOURLY:
        return Taken.LIMITED
    ticket_id = await _replied(repo, box, mail)
    if ticket_id is not None and await _reply(
        session, box, mail, remote_id, digest, ticket_id, now
    ):
        await mail_live.changed(session, box)  # a ref written (R16-5)
        await _tell(session, box, mail, ticket_id)
        return Taken.REPLY
    title, description = quoting.as_ticket(mail)
    try:
        async with session.begin_nested():
            ticket = await create_from_outside(
                session,
                box.org_id,
                box.space_id,
                title=title,
                description_md=description,
                automatic=mail.automatic,
            )
            ref = _ref(box, remote_id, mail, digest, ticket.space_id, now)
            ref.ticket_id = ticket.id
            await RefRepository(session, box.org_id).add(ref)
    except IntegrityError:  # a person took it as a ticket meanwhile
        return Taken.DUPLICATE
    await mail_live.changed(session, box)
    await _tell(session, box, mail, ticket.id)
    return Taken.ID_REUSED if reused else Taken.TICKET


async def _tell(session: AsyncSession, box: Mailbox, mail: ReadMail, ticket_id: uuid.UUID) -> None:
    if mail.automatic:
        return
    await emit(
        session,
        type=RECEIVED,
        actor=system_actor(box.org_id),
        space_id=box.space_id,
        subject_type="ticket",
        subject_id=ticket_id,
        payload={"ticket_id": str(ticket_id)},
    )


async def _own(repo: IntakeRepository, box: Mailbox, mail: ReadMail) -> bool:
    if not mail.message_id or not box.address:
        return False
    if mail.sender.address.casefold() != box.address.casefold():
        return False
    return await repo.sent_from(box.id, mail.message_id)


async def _replied(repo: IntakeRepository, box: Mailbox, mail: ReadMail) -> uuid.UUID | None:
    """The ticket the mail answers: the nearest id of its `In-Reply-To`, then its
    `References` from the last, that names a ticket's mail or a reply sent from one,
    among the tickets of the mailbox's own space (R15b-4)."""
    named = [mail.in_reply_to] if mail.in_reply_to else []
    named += [ref for ref in reversed(mail.references) if ref not in named]
    if not named:
        return None
    assert box.space_id is not None
    hashes = [identity_hash(i, "") for i in named]
    by_hash = await repo.tickets_by_hash(box.id, box.space_id, hashes)
    by_draft = await repo.tickets_by_draft(box.id, box.space_id, named)
    for message_id in named:
        found = by_hash.get(identity_hash(message_id, "")) or by_draft.get(message_id)
        if found is not None:
            return found
    return None


async def _reply(
    session: AsyncSession,
    box: Mailbox,
    mail: ReadMail,
    remote_id: str,
    digest: str,
    ticket_id: uuid.UUID,
    now: datetime,
) -> bool:
    """Posted into the ticket's thread; False when the ticket is gone meanwhile."""
    found = await TicketThreadRepository(session, box.org_id).ticket_and_thread(ticket_id)
    if found is None:
        return False
    _, thread = found
    message = await post_mail(
        session,
        thread,
        body=quoting.as_message(mail),
        client_id=client_id(box.id, digest, thread.id),
    )
    assert thread.space_id is not None
    ref = _ref(box, remote_id, mail, digest, thread.space_id, now)
    ref.message_id_row = message.id
    await RefRepository(session, box.org_id).add(ref)
    return True


def _ref(
    box: Mailbox,
    remote_id: str,
    mail: ReadMail,
    digest: str,
    space_id: uuid.UUID,
    now: datetime,
) -> MailRef:
    return MailRef(
        org_id=box.org_id,
        mailbox_id=box.id,
        remote_id=remote_id,
        message_id=mail.message_id,
        message_id_hash=digest,
        space_id=space_id,
        created_at=now,
    )
