"""The local side of a linked event (plan M10 decisions 12 and 14, task 13b): reading
it as reconciled, and writing a remote state into it, inside the caller's transaction.

- `rows_of`: the live series (or single event) with its overrides and external
  addresses, locked like every write's lock of an event row, as the account's person
  sees it, and its hash (`canonical.content_hash`). A row she does not see in full by
  the lists' rule (`sight.of(..., named=False)`, never admin power) is never sent nor
  kept (review R13b-1): a series she does not see so is None, as if gone (a linked one
  is deleted remotely); an override she does not see so is left out, its occurrence
  an EXDATE. None once it is gone (a tombstone, or deleted); `Unreadable` when the
  stored series no longer reads (such a row is skipped, never deleted remotely).
- `write_remote`: the remote draft written through the one import path
  (`importing.write_parsed`: matched by UID in the calendar, times checked, each event
  in a savepoint, announced, so reminders reckon) as the account's person; a
  `busy_only` link stores the times alone (`canonical.busy_draft`). The provider's
  alarms are taken only when the event is first made here; every later write keeps
  her reminders (review R13b-8). A UID another remote object of the link holds
  already is skipped (`UID_TAKEN`): the first keeps the event (review R13b-3). Its
  event link then holds the ETag and the hash of the rows as written (so the next read
  of the same object finds nothing changed); her own answer the provider names
  (`Content.own`) becomes her attendee row (`answer_as_drafted`, task 14). A draft the
  import leaves out keeps the
  stored rows and no new link; it is counted. Overrides the remote state no longer
  holds go outright, with no tombstone (re-check M10a: a mirror keeps none).
- `delete_local`: the event goes outright like a subscription's (`removal.py`): the
  remote one is gone; never one holding a row she does not see in full (`hides`,
  re-check RC13b-3: her own delete here is refused so too).
- `keep_conflict`: the local version that lost, as plain data (`canonical.kept`), for
  its person, 30 days (`core/retention.py`); she is told (`telling.tell`, task 13c).
"""

import uuid
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace

from sqlalchemy import and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import actor_for
from app.core.actor import Actor
from app.modules.auth.context import AuthContext
from app.modules.calendars import importing
from app.modules.calendars.attendee_models import CalendarEventAttendee
from app.modules.calendars.attendee_models import Response as Answer
from app.modules.calendars.attendee_repository import AttendeeRepository
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_repository import EventRepository
from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.ical.reading import Parsed
from app.modules.calendars.recurrence import SeriesInvalid
from app.modules.calendars.removal import remove_outright
from app.modules.calendars.sync import canonical, repository
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState, LinkMode
from app.modules.calendars.sync.provider import RemoteItem
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository
from app.modules.calendars.sync.telling import tell
from app.modules.calendars.sync.withdrawal import hold_copies
from app.modules.calendars.transfer_repository import TransferRepository

SKIPPED = "skipped"
UID_TAKEN = "skipped_uid_taken"
HIDDEN = "skipped_hidden"


class Unreadable(Exception):  # noqa: N818 (a state of the stored row)
    """The stored series no longer reads (`SeriesInvalid`): the row is skipped."""


@dataclass(frozen=True, slots=True)
class Rows:
    master: CalendarEvent
    overrides: Sequence[CalendarEvent]
    draft: EventDraft
    hash: bytes


async def person(session: AsyncSession, user_id: uuid.UUID) -> Actor:
    found = await repository.user(session, user_id)
    assert found is not None  # the account's foreign key
    return await actor_for(session, AuthContext(user=found))


async def rows_of(
    session: AsyncSession, actor: Actor, event_id: uuid.UUID, *, busy_only: bool
) -> Rows | None:
    """The event as the account's person (`actor`) sees it; None when gone or not seen
    in full."""
    events = EventRepository(session, actor.org_id)
    master = await events.lock(event_id)
    if master is None or master.deleted_at is not None:
        return None
    live = [o for o in await events.overrides_of(master.id) if o.deleted_at is None]
    full = await EventLinkRepository(session, actor.org_id).full_rows(
        actor, [master.id, *(o.id for o in live)]
    )
    if master.id not in full:
        return None
    shown = [o for o in live if o.id in full]
    hidden = [o.recurrence_id for o in live if o.id not in full and o.recurrence_id]
    found = await TransferRepository(session, actor.org_id).addresses_of(
        [master.id, *(o.id for o in shown)]
    )
    addresses = {
        row_id: [a.email for a in attendees if a.email] for row_id, attendees in found.items()
    }
    links = EventLinkRepository(session, actor.org_id)
    own = await links.answers(actor, [master.id, *(o.id for o in shown)])
    try:
        draft = canonical.draft_of(master, shown, addresses, left_out=hidden, own=own)
    except (SeriesInvalid, ValueError):
        raise Unreadable() from None
    return Rows(master, shown, draft, canonical.draft_hash(draft, busy_only=busy_only))


def kept_text(link: LinkInfo, item: RemoteItem) -> str | None:
    """The resource's text as read, kept only where a push may merge into it: a
    `two_way` link (a busy-only link keeps times alone; review M10b-B-2)."""
    return item.text if link.mode == LinkMode.TWO_WAY else None


async def write_remote(
    session: AsyncSession,
    actor: Actor,
    link: LinkInfo,
    known: CalendarEventLink | None,
    item: RemoteItem,
    counts: Counter[str],
) -> bool:
    """The remote item written over the local event (`known`'s) or as a new one;
    whether it was written."""
    assert item.draft is not None
    busy_only = link.mode == LinkMode.BUSY_ONLY
    draft = canonical.busy_draft(item.draft) if busy_only else item.draft
    repo = EventLinkRepository(session, actor.org_id)
    calendar = await SyncRepository(session, actor.org_id).calendar(link.calendar_id)
    transfer = TransferRepository(session, actor.org_id)
    deletable = and_(CalendarEvent.calendar_id == calendar.id, CalendarEvent.uid == draft.uid)
    if known is not None:  # the rows this write may delete, copies first (RC16-2)
        deletable = or_(deletable, CalendarEvent.id == known.event_id)
    await hold_copies(session, actor.org_id, deletable)
    held = await transfer.series_by_uid(calendar.id, draft.uid)
    moved = known is not None and (held is None or held.id != known.event_id)
    if moved and known is not None and await hides(session, actor, known.event_id):
        counts[SKIPPED] += 1
        counts[HIDDEN] += 1
        return False  # the remote UID changed: its old event would go
    if held is not None:
        holder = await repo.of_event(link.id, held.id)
        if holder is not None and holder.remote_id != item.remote_id:
            counts[SKIPPED] += 1
            counts[UID_TAKEN] += 1
            return False
        draft = replace(draft, alarms=())  # her reminders stay
    written = await importing.write_parsed(session, actor, calendar, Parsed([draft], Counter()))
    if written.left_out:
        counts[SKIPPED] += 1
        return False
    master = await transfer.series_by_uid(calendar.id, draft.uid)
    assert master is not None  # just written
    if known is not None and known.event_id != master.id:  # the remote UID changed
        await delete_local(session, actor, known.event_id)
        known = None
    await repo.purge_tombstones(master.id)  # overrides the provider dropped
    await answer_as_drafted(session, actor, master, draft)
    try:
        rows = await rows_of(session, actor, master.id, busy_only=busy_only)
    except Unreadable:
        rows = None
    if rows is None:  # not hers to see in full (an event of someone else, same UID)
        counts[SKIPPED] += 1
        return False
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
    known.lossy, known.partial, known.withdrawn = item.lossy, False, False
    known.remote_text = kept_text(link, item)
    known.state = EventLinkState.SYNCED
    known.version += 1
    counts["pulled"] += 1
    return True


async def answer_as_drafted(
    session: AsyncSession, actor: Actor, master: CalendarEvent, draft: EventDraft
) -> None:
    """Her own answer on each row the provider names it for (`Content.own`): her
    attendee row (a principal, never her address), made where she has none."""
    events = EventRepository(session, actor.org_id)
    rows = {None: master} | {
        o.recurrence_id: o for o in await events.overrides_of(master.id) if not o.deleted_at
    }
    parts = [(None, draft.content), *((o.recurrence_id, o.content) for o in draft.overrides)]
    attendees = AttendeeRepository(session, actor.org_id)
    for named, content in parts:
        row = rows.get(named)
        if row is None or content.own is None:
            continue
        mine = await attendees.mine(row.id, actor.principal)
        if mine is None:
            await attendees.add([invited(row, actor, Answer(content.own.value))])
        elif mine.response != content.own.value:
            mine.response = Answer(content.own.value)


def invited(row: CalendarEvent, actor: Actor, response: Answer) -> CalendarEventAttendee:
    return CalendarEventAttendee(
        org_id=row.org_id,
        event_id=row.id,
        principal_type=actor.principal.type,
        principal_id=actor.principal.id,
        response=response,
    )


async def hides(session: AsyncSession, actor: Actor, event_id: uuid.UUID) -> bool:
    """Whether the live series holds a row the account's person does not see in full
    (she may not delete it here either: 403 `event.private`)."""
    events = EventRepository(session, actor.org_id)
    master = await events.lock(event_id)
    if master is None or master.deleted_at is not None:
        return False
    live = [master.id, *(o.id for o in await events.overrides_of(master.id) if not o.deleted_at)]
    full = await EventLinkRepository(session, actor.org_id).full_rows(actor, live)
    return len(full) < len(live)


async def delete_local(session: AsyncSession, actor: Actor, event_id: uuid.UUID) -> bool:
    """The event goes outright; False (nothing done) when it holds a row she does not
    see in full (re-check RC13b-3). The copies' event links first, before the event
    (re-check RC16-2)."""
    rows = or_(CalendarEvent.id == event_id, CalendarEvent.series_id == event_id)
    await hold_copies(session, actor.org_id, rows)
    if await hides(session, actor, event_id):
        return False
    events = EventRepository(session, actor.org_id)
    master = await events.lock(event_id)
    if master is not None and master.deleted_at is None:
        await remove_outright(session, actor, [master])
    return True


async def keep_conflict(
    session: AsyncSession,
    actor: Actor,
    account_id: uuid.UUID,
    rows: Rows,
    *,
    remote_deleted: bool,
) -> None:
    await EventLinkRepository(session, actor.org_id).add_conflict(
        CalendarSyncConflict(
            org_id=actor.org_id,
            user_id=actor.principal.id,
            account_id=account_id,
            event_id=None if remote_deleted else rows.master.id,
            remote_deleted=remote_deleted,
            kept=canonical.kept(rows.draft),
        )
    )
    await tell(session, actor.org_id, actor.principal.id, account_id)
