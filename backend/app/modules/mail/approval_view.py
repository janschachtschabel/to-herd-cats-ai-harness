"""What the person asked to release an agent's `send_mail` reads (plan M11 decision 19,
task 19): the draft in exactly the version the release is bound to, from the mailbox
the release is bound to.

The card in the conversation names the tool alone (`agents/approvals/cards.py`); the
person asked reads the mail through `GET /api/approvals/{id}` (`agents/approvals/
shown.py`): the mailbox (its label and the address it sends from, the one sender,
decision 15), the recipients, the subject and the text, as `for_draft` reads them now.
A draft changed since (its `version`), sent, discarded or gone, or a mailbox with
another server or access since (`route_version`, task 11) is `Stale`: nothing of it is
shown, and the release could no longer run (`approvals/gate.py` finds the fingerprint
changed). `may_send` says whether the person may still send from the mailbox by her
rights now (her own while she holds `mail.connect`; a team one with `mail.send` as a
member: never by admin power, which would read a team's draft unaudited, review M11
R19M-4), without an audit; else the view is not shown and she may not release it. A
reply names its target (review M11 R19M-10): the ticket's key when the draft answers
the mail of a ticket she reads as a member, else only that it is a reply (never the
`Message-ID`). Plain values out; nothing here is logged (I1)."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, held_by_admin_power
from app.core.principal import PrincipalType
from app.modules.mail.draft_models import DraftState
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.draft_texts import people_of
from app.modules.mail.mime.headers import Address
from app.modules.mail.ref_repository import RefRepository
from app.modules.mail.repository import MailboxRepository
from app.modules.tickets.models import ticket_key


@dataclass(frozen=True, slots=True)
class Shown:
    mailbox_id: uuid.UUID
    label: str
    sender: str  # the mailbox's address, the one sender
    to: tuple[Address, ...]
    cc: tuple[Address, ...]
    subject: str
    text: str
    reply: bool  # it answers a mail (`In-Reply-To`)
    reply_ticket: str | None = None  # the key of the ticket whose mail it answers


@dataclass(frozen=True, slots=True)
class Stale:
    """The draft or its mailbox changed since the release was asked."""


async def for_draft(
    session: AsyncSession,
    actor: Actor,
    draft_id: uuid.UUID,
    version: int,
    route_version: int,
) -> Shown | Stale:
    org_id = actor.org_id
    draft = await DraftRepository(session, org_id).get(draft_id)
    if draft is None or draft.version != version or draft.state != DraftState.DRAFT:
        return Stale()
    box = await MailboxRepository(session, org_id).get(draft.mailbox_id)
    if box is None or box.route_version != route_version or box.address is None:
        return Stale()
    return Shown(
        box.id,
        box.label,
        box.address,
        people_of(draft.to),
        people_of(draft.cc),
        draft.subject,
        draft.text,
        draft.in_reply_to is not None,
        await _ticket(session, actor, draft.mail_ref_id),
    )


async def _ticket(session: AsyncSession, actor: Actor, ref_id: uuid.UUID | None) -> str | None:
    found = (
        None if ref_id is None else await RefRepository(session, actor.org_id).ticket_of_ref(ref_id)
    )
    if found is None or not await _as_member(session, actor, Action.TICKET_READ, found[1]):
        return None
    return ticket_key(found[0])


async def _as_member(
    session: AsyncSession, actor: Actor, action: Action, space_id: uuid.UUID
) -> bool:
    """`can`, by her memberships alone (never admin power, which would be unaudited)."""
    return await can(session, actor, action, space_id) and not await held_by_admin_power(
        session, actor, action, space_id
    )


async def may_send(session: AsyncSession, actor: Actor, mailbox_id: uuid.UUID) -> bool:
    box = await MailboxRepository(session, actor.org_id).get(mailbox_id)
    if box is None or actor.principal.type != PrincipalType.USER:
        return False
    if box.owner_id is not None:
        return box.owner_id == actor.principal.id and await can(session, actor, Action.MAIL_CONNECT)
    assert box.space_id is not None
    return await _as_member(session, actor, Action.MAIL_SEND, box.space_id)
