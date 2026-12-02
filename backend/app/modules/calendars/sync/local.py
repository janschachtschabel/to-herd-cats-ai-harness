"""The local side of a linked event (plan M10 decisions 12 and 14, task 13b): reading
it as reconciled, and writing a remote state into it, inside the caller's transaction.

- `rows_of`: the live series (or single event) with its overrides and external
  addresses, locked like every write's lock of an event row, and its hash
  (`canonical.content_hash`); None once it is gone (a tombstone, or deleted).
- `write_remote`: the remote draft written through the one import path
  (`importing.write_parsed`: matched by UID in the calendar, times checked, each event
  in a savepoint, announced, so reminders reckon) as the account's person; a
  `busy_only` link stores the times alone (`canonical.busy_draft`). Its event link
  then holds the ETag and the hash of the rows as written (so the next read of the
  same object finds nothing changed). A draft the import leaves out keeps the stored
  rows and no new link; it is counted. Overrides the remote state no longer holds go
  outright, with no tombstone (re-check M10a: a mirror keeps none).
- `delete_local`: the event goes outright like a subscription's (`removal.py`): the
  remote one is gone.
- `keep_conflict`: the local version that lost, as plain data (`canonical.kept`), for
  its person, 30 days (`core/retention.py`).
"""

import uuid
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import actor_for
from app.core.actor import Actor
from app.modules.auth.context import AuthContext
from app.modules.calendars import importing
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.ical.reading import Parsed
from app.modules.calendars.recurrence import SeriesInvalid
from app.modules.calendars.removal import remove_outright
from app.modules.calendars.sync import canonical
from app.modules.calendars.sync.models import (
    CalendarEventLink,
    CalendarSyncConflict,
    EventLinkState,
    LinkMode,
)
from app.modules.calendars.sync.provider import RemoteItem
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository
from app.modules.calendars.transfer_repository import TransferRepository
from app.modules.users.models import User


@dataclass(frozen=True, slots=True)
class Rows:
    master: CalendarEvent
    overrides: Sequence[CalendarEvent]
    draft: EventDraft
    hash: bytes


async def person(session: AsyncSession, user_id: uuid.UUID) -> Actor:
    user = await session.get(User, user_id)
    assert user is not None  # the account's foreign key
    return await actor_for(session, AuthContext(user=user))


async def rows_of(
    session: AsyncSession, org_id: uuid.UUID, event_id: uuid.UUID, *, busy_only: bool
) -> Rows | None:
    events = EventRepository(session, org_id)
    master = await events.lock(event_id)
    if master is None or master.deleted_at is not None:
        return None
    overrides = await events.overrides_of(master.id)
    found = await TransferRepository(session, org_id).addresses_of(
        [master.id, *(o.id for o in overrides)]
    )
    addresses = {
        row_id: [a.email for a in attendees if a.email] for row_id, attendees in found.items()
    }
    try:
        draft = canonical.draft_of(master, overrides, addresses)
    except (SeriesInvalid, ValueError):
        return None
    return Rows(master, overrides, draft, canonical.draft_hash(draft, busy_only=busy_only))


async def write_remote(
    session: AsyncSession,
    actor: Actor,
    link: LinkInfo,
    known: CalendarEventLink | None,
    item: RemoteItem,
    counts: Counter[str],
) -> None:
    """The remote item written over the local event (`known`'s) or as a new one."""
    assert item.draft is not None
    busy_only = link.mode == LinkMode.BUSY_ONLY
    draft = canonical.busy_draft(item.draft) if busy_only else item.draft
    repo = SyncRepository(session, actor.org_id)
    calendar = await repo.calendar(link.calendar_id)
    written = await importing.write_parsed(session, actor, calendar, Parsed([draft], Counter()))
    if written.left_out:
        counts["skipped"] += 1
        return
    master = await TransferRepository(session, actor.org_id).series_by_uid(calendar.id, draft.uid)
    assert master is not None  # just written
    if known is not None and known.event_id != master.id:  # the remote UID changed
        await delete_local(session, actor, known.event_id)
        known = None
    await repo.purge_tombstones(master.id)  # overrides the provider dropped
    rows = await rows_of(session, actor.org_id, master.id, busy_only=busy_only)
    assert rows is not None
    if known is None:
        known = await repo.add_event_link(
            CalendarEventLink(
                org_id=actor.org_id,
                link_id=link.id,
                event_id=master.id,
                remote_id=item.remote_id,
                version=1,
            )
        )
    known.etag = item.etag
    known.content_hash = rows.hash
    known.organiser_is_self = item.organiser_is_self
    known.state = EventLinkState.SYNCED
    known.version += 1
    counts["pulled"] += 1


async def delete_local(session: AsyncSession, actor: Actor, event_id: uuid.UUID) -> None:
    events = EventRepository(session, actor.org_id)
    master = await events.lock(event_id)
    if master is not None and master.deleted_at is None:
        await remove_outright(session, actor, [master])


async def keep_conflict(
    session: AsyncSession,
    actor: Actor,
    account_id: uuid.UUID,
    rows: Rows,
    *,
    remote_deleted: bool,
) -> None:
    await SyncRepository(session, actor.org_id).add_conflict(
        CalendarSyncConflict(
            org_id=actor.org_id,
            user_id=actor.principal.id,
            account_id=account_id,
            event_id=None if remote_deleted else rows.master.id,
            remote_deleted=remote_deleted,
            kept=canonical.kept(rows.draft),
        )
    )
