"""A mailbox changed, live (plan M11 decision 25, review M11 R16-5).

- `changed(session, box, actor=None)`: one outbox event `mail.changed` in the
  caller's transaction, naming the mailbox (and its space, or its person) by id only
  (I1: never an address, a label, a subject or any content). Emitted when a mailbox's
  state or settings change (connected, changed, checked, connected again, paused,
  resumed, let go, the intake's failures and pause), when the intake or a take-over
  writes a ref of it, and when a draft of a team mailbox is made, saved, sent or
  discarded, or a draft of a person's mailbox by an agent's run (review M11 R19M-6:
  her own tab did not make that change). Without an actor it is the system's.
- `publish` (handler `mail_live`): a team mailbox's becomes one `mail.changed` for its
  space, for the members who read mail there (`mail.read`, never by admin power:
  `messaging/live_repository._holds`); a person's for her alone. A client reloads
  that mailbox's stored lists (the mailboxes, its drafts, the tickets' mail refs);
  nothing that asks a mail server is asked again on its own."""

import uuid
from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Acting, Event, EventActor, NewEvent, emit_many
from app.core.principal import Principal
from app.modules.mail import notice_repository
from app.modules.mail.models import Mailbox
from app.modules.messaging.live_events import LIVE_CHANNEL, MAIL, MAX_PAYLOAD_BYTES, LiveEvent

CHANGED = "mail.changed"
TYPES = (CHANGED,)


def _event(box: Mailbox) -> NewEvent:
    payload = {"mailbox_id": str(box.id)}
    if box.owner_id is not None:
        payload["user_id"] = str(box.owner_id)
    return NewEvent(CHANGED, box.space_id, "mailbox", box.id, payload)


async def changed(session: AsyncSession, box: Mailbox, actor: Acting | None = None) -> None:
    await changed_all(session, box.org_id, [box], actor)


async def changed_all(
    session: AsyncSession,
    org_id: uuid.UUID,
    boxes: Iterable[Mailbox],
    actor: Acting | None = None,
) -> None:
    events = [_event(box) for box in boxes]
    acting = actor if actor is not None else EventActor(org_id, Principal.system())
    await emit_many(session, actor=acting, events=events)


async def draft_changed(
    session: AsyncSession,
    org_id: uuid.UUID,
    mailbox_id: uuid.UUID,
    space_id: uuid.UUID | None,
    actor: Acting | None = None,
    *,
    owner_id: uuid.UUID | None = None,
) -> None:
    """A draft of the mailbox was made, saved, sent or discarded: announced for a team
    mailbox; for a person's only with `owner_id` (an agent's run made the change, her
    own tab did not, review M11 R19M-6), to her alone."""
    payload = {"mailbox_id": str(mailbox_id)}
    if space_id is None:
        if owner_id is None:
            return
        payload["user_id"] = str(owner_id)
    event = NewEvent(CHANGED, space_id, "mailbox", mailbox_id, payload)
    acting = actor if actor is not None else EventActor(org_id, Principal.system())
    await emit_many(session, actor=acting, events=[event])


def shown(box: Mailbox) -> tuple[object, ...]:
    """What a mailbox's readers see of its state (a change of it is announced)."""
    return (box.state, box.pause_code, box.last_code)


async def if_shown_changed(session: AsyncSession, box: Mailbox, before: tuple[object, ...]) -> None:
    """The intake's writes (`poll_work`, `polling`): announced when `shown` changed."""
    if shown(box) != before:
        await changed(session, box)


async def changed_ids(
    session: AsyncSession, org_id: uuid.UUID, ids: Iterable[uuid.UUID], actor: Acting | None = None
) -> None:
    """`changed_all` for the mailboxes `ids` (already locked by the caller)."""
    boxes = await notice_repository.mailboxes(session, org_id, list(ids))
    await changed_all(session, org_id, boxes, actor)


def live_event(event: Event) -> LiveEvent | None:
    mailbox = event.payload.get("mailbox_id")
    person = event.payload.get("user_id")
    if not isinstance(mailbox, str) or (event.space_id is None) == (person is None):
        return None
    return LiveEvent(
        name=MAIL,
        org_id=event.org_id,
        conversation_id=None,
        message_id=None,
        parent_id=None,
        user_id=uuid.UUID(person) if isinstance(person, str) else None,
        space_id=event.space_id,
        mailbox_id=uuid.UUID(mailbox),
    )


async def publish(session: AsyncSession, event: Event) -> None:
    """Outbox handler: NOTIFY every API process (sent when the lane commits)."""
    live = live_event(event)
    if live is None:
        return
    payload = live.payload()
    if len(payload.encode()) > MAX_PAYLOAD_BYTES:  # ids only: cannot happen
        raise ValueError("live payload too large")
    await session.execute(select(func.pg_notify(LIVE_CHANNEL, payload)))
