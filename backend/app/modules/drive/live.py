"""Drive link changes, as outbox events and live (plan M11 decision 25, task 4):

- `announce(session, actor, kind, link)`: one outbox event `drive_link.created`,
  `.updated` or `.deleted` in the caller's transaction, naming the link's space and
  the link's id only (I1: never a title, a name or a file id). A ticket's link also
  goes into the ticket's timeline (`ticket.updated`, field `drive_link`: the link's id,
  `ticket.drive_linked`/`ticket.drive_unlinked`).
- `publish` (handler `drive_live`): each becomes one `drive.changed` for the space, with
  the space's id alone, for the space's members (never by admin power,
  `messaging/live_repository._holds`): a client reloads the space's link lists. The
  plan named the target's ids too; the space's alone keeps a draft page's id from
  readers who do not see drafts."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.outbox import Event, emit
from app.modules.drive.link_models import DriveLink
from app.modules.messaging.live_events import DRIVE, LIVE_CHANNEL, MAX_PAYLOAD_BYTES, LiveEvent
from app.modules.tickets.base import emit_change
from app.modules.tickets.events import TICKET_UPDATED, Field
from app.modules.tickets.models import WorkItem

CREATED = "drive_link.created"
UPDATED = "drive_link.updated"
DELETED = "drive_link.deleted"
TYPES = (CREATED, UPDATED, DELETED)


async def announce(
    session: AsyncSession,
    actor: Actor,
    kind: str,
    link: DriveLink,
    ticket: WorkItem | None = None,
) -> None:
    await emit(
        session,
        type=kind,
        actor=actor,
        space_id=link.space_id,
        subject_type="drive_link",
        subject_id=link.id,
        payload={"link_id": str(link.id)},
    )
    if ticket is not None and kind in (CREATED, DELETED):
        change = (None, link.id) if kind == CREATED else (link.id, None)
        await emit_change(session, actor, TICKET_UPDATED, ticket, {Field.DRIVE_LINK: change})


def live_event(event: Event) -> LiveEvent | None:
    if event.space_id is None:
        return None
    return LiveEvent(
        name=DRIVE,
        org_id=event.org_id,
        conversation_id=None,
        message_id=None,
        parent_id=None,
        user_id=None,
        space_id=event.space_id,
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
