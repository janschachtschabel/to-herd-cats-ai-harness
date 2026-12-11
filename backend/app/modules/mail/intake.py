"""What the intake makes of one new mail of a team mailbox (plan M11 decisions 17 and
18, task 15b), written as the system in the poll's transaction, the mailbox's row locked
(M11's lock order 4: mailbox → ticket → `mail_ref`).

`take(session, box, mail, listed, now=)` → `Taken`:

- `own`: the mailbox's own sent mail coming back (from its address, with the
  Message-ID of one of its drafts that may have gone out): passed over.
- `duplicate`: the mailbox took the mail already (a ticket, the intake's or a person's,
  or a mail message the intake posted; by its identity, `ref_models.identity_hash`), or
  a person took it as a ticket meanwhile (the unique index: her ticket wins, ours is
  rolled back in a savepoint).
- `reply`: its `In-Reply-To` or `References` name a mail this mailbox made a ticket of,
  or a reply this mailbox sent from a ticket (`mail_draft.message_id`, its
  `mail_ref_id`): posted into that ticket's thread as a message of kind `mail`
  (`messaging/mail_messages.post_mail`; its `client_id` derived from mailbox, identity
  and thread, so a second try writes nothing), its ref kept.
- `ticket`: a new ticket in the mailbox's space, reported by the system
  (`tickets/intake.create_from_outside`), its text quoted (`quoting.as_ticket`: fenced,
  never acting), its ref kept.
- `id_reused`: a ticket too, for a mail carrying a Message-ID the mailbox already took
  from another mail (the sender chooses it; ruling on review R14): keyed by its remote
  id instead, never dropped. A mail renumbered by a new IMAP UIDVALIDITY is the same
  mail (`duplicate`).
- `limited`: `HOURLY` (60) tickets of the mailbox's mail within the last hour: nothing
  written; the poll stops there and its cursor stays (nothing is lost).

The system never answers a mail (no acknowledgement: no mail loop), and nothing here
asks a provider."""

import uuid
from datetime import datetime, timedelta
from enum import StrEnum

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import quoting, remote_ids
from app.modules.mail.intake_repository import IntakeRepository
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.models import Mailbox, MailboxKind
from app.modules.mail.provider import Listed
from app.modules.mail.ref_models import MailRef, identity_hash
from app.modules.mail.ref_repository import RefRepository
from app.modules.messaging.mail_messages import post_mail
from app.modules.tickets.intake import create_from_outside
from app.modules.tickets.thread_repository import TicketThreadRepository

HOURLY = 60
HOUR = timedelta(hours=1)
LIMITED = "mail.intake_limited"


class Taken(StrEnum):
    TICKET = "ticket"
    ID_REUSED = "id_reused"
    REPLY = "reply"
    OWN = "own"
    DUPLICATE = "duplicate"
    LIMITED = "limited"


def same_mail(kind: str, stored: str, remote_id: str) -> bool:
    """`stored` and `remote_id` name one mail: the same id, or IMAP ids of different
    UIDVALIDITYs (the server renumbered its mails; nothing tells them apart)."""
    if stored == remote_id:
        return True
    if kind != MailboxKind.IMAP:
        return False
    try:
        return remote_ids.imap(stored)[0] != remote_ids.imap(remote_id)[0]
    except remote_ids.InvalidRemoteId:
        return False


def client_id(mailbox_id: uuid.UUID, digest: str, conversation_id: uuid.UUID) -> uuid.UUID:
    """A mail message's idempotency key: one per mailbox, mail and thread."""
    return uuid.uuid5(mailbox_id, f"{digest}:{conversation_id}")


async def take(
    session: AsyncSession, box: Mailbox, mail: ReadMail, listed: Listed, *, now: datetime
) -> Taken:
    assert box.space_id is not None
    repo = IntakeRepository(session, box.org_id)
    remote_id = listed.remote_id
    if await _own(repo, box, mail):
        return Taken.OWN
    digest = identity_hash(mail.message_id, remote_id)
    reused = False
    known = await repo.taken(box.id, digest)
    if known:
        if any(same_mail(box.kind, ref.remote_id, remote_id) for ref in known):
            return Taken.DUPLICATE
        digest, reused = identity_hash(None, remote_id), True
        if await repo.taken(box.id, digest):
            return Taken.DUPLICATE
    ticket_id = await _replied(repo, box, mail)
    if ticket_id is not None and await _reply(
        session, box, mail, remote_id, digest, ticket_id, now
    ):
        return Taken.REPLY
    if await repo.tickets_since(box.id, now - HOUR) >= HOURLY:
        return Taken.LIMITED
    title, description = quoting.as_ticket(mail)
    try:
        async with session.begin_nested():
            ticket = await create_from_outside(
                session, box.org_id, box.space_id, title=title, description_md=description
            )
            ref = _ref(box, remote_id, mail, digest, ticket.space_id, now)
            ref.ticket_id = ticket.id
            await RefRepository(session, box.org_id).add(ref)
    except IntegrityError:  # a person took it as a ticket meanwhile
        return Taken.DUPLICATE
    return Taken.ID_REUSED if reused else Taken.TICKET


async def _own(repo: IntakeRepository, box: Mailbox, mail: ReadMail) -> bool:
    if not mail.message_id or not box.address:
        return False
    if mail.sender.address.casefold() != box.address.casefold():
        return False
    return await repo.sent_from(box.id, mail.message_id)


async def _replied(repo: IntakeRepository, box: Mailbox, mail: ReadMail) -> uuid.UUID | None:
    """The ticket the mail answers: the nearest id of its `In-Reply-To`, then its
    `References` from the last, that names a ticket's mail or a reply sent from one."""
    named = [mail.in_reply_to] if mail.in_reply_to else []
    named += [ref for ref in reversed(mail.references) if ref not in named]
    if not named:
        return None
    by_hash = await repo.tickets_by_hash(box.id, [identity_hash(i, "") for i in named])
    by_draft = await repo.tickets_by_draft(box.id, named)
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
