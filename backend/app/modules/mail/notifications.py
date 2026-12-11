"""Telling people a mailbox rests (plan M11 decision 25, task 15a): the one notification
`mail_paused`, in the caller's transaction.

Told on the turn only, never again while the mailbox stays so:

- `refused(...)`: a call's credentials were refused (`backoff.after_call` through
  `BackoffRepository.failed`, also a send's) and a usable mailbox turned
  `needs_reconnect` now;
- `paused(session, mailbox, code)`: the caller rested the mailbox with `code` (its
  `last_code`): "Prüfen" refused the credentials (`mailbox_changes`), a moved mail app
  took the access (`ending.access_lost`), and the intake's pause after five failures in
  a row (task 15b);
- `resumed(session, org_id, ids)`: a mailbox the switch or a reactivation resumed comes
  back waiting for a new password or consent (review M11 R3-3): told then, not when it
  was paused.

Who is told: a person's mailbox its owner; a space's the people who moderate the space
now (`spaces/moderators.py`). The activity shows it while that holds
(`messaging/activity_mail.py`), with the mailbox's label and state, never an address
or content. Announced live as the system (ids only)."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventActor
from app.core.principal import Principal
from app.modules.mail import live as mail_live
from app.modules.mail import notice_repository
from app.modules.mail.models import Mailbox, MailboxState
from app.modules.messaging.notifications import announce_as
from app.modules.spaces.moderators import space_moderators


async def tell(session: AsyncSession, mailbox: Mailbox) -> int:
    """Tells the mailbox's owner or its space's moderators; how many were told."""
    if mailbox.owner_id is not None:
        people = [mailbox.owner_id]
    else:
        assert mailbox.space_id is not None
        people = await space_moderators(session, mailbox.org_id, mailbox.space_id)
    told = await notice_repository.tell(session, mailbox.org_id, mailbox.id, people)
    system = EventActor(mailbox.org_id, Principal.system())
    for notification in told:
        await announce_as(session, system, mailbox.space_id, notification)
    return len(told)


async def paused(session: AsyncSession, mailbox: Mailbox, code: str) -> int:
    """`mailbox` (locked) rests now for `code`: noted and told."""
    mailbox.last_code = code
    await session.flush()
    return await tell(session, mailbox)


async def refused(session: AsyncSession, org_id: uuid.UUID, mailbox_id: uuid.UUID) -> int:
    """The mailbox `mailbox_id` turned `needs_reconnect` now: told."""
    found = await notice_repository.mailboxes(session, org_id, [mailbox_id])
    if not found:
        return 0
    await mail_live.changed(session, found[0])  # turned `needs_reconnect` (R16-5)
    return await tell(session, found[0])


async def resumed(session: AsyncSession, org_id: uuid.UUID, ids: Sequence[uuid.UUID]) -> int:
    """Of the resumed `ids`, those that come back waiting for a new password or
    consent after they had one (an address) are told."""
    told = 0
    for mailbox in await notice_repository.mailboxes(session, org_id, ids):
        waiting = mailbox.shown_state == MailboxState.NEEDS_RECONNECT
        if waiting and mailbox.address is not None:
            told += await tell(session, mailbox)
    return told
