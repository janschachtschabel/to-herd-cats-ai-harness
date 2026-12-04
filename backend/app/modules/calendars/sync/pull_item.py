"""One remote item against its local event (plan M10 decision 14, tasks 13b and 14):
the reconcile decision of a read and what it writes, in the page's transaction
(`pull.py` runs each in a savepoint).

- `reconcile.decide` on the base (its event link), the local event and the remote
  item: pulled, deleted locally (outright, no tombstone), kept as a conflict when
  both sides changed (only once the remote state is written: a state the import
  refuses keeps the local one and no conflict), or left for the push (its event link
  `dirty`, with the remote ETag: the object is unchanged there, review R13b-9). A new
  ETag over the same content only renews the ETag. Our own send whose answer was
  lost, read back under the remote id formed here, is answered with the local state
  (`_echo`, review R13b-6); so is a send that did not finish (`_half_sent`, the link
  `partial`, review R14-1).
- A remote deletion of a series holding an occurrence she does not see in full is not
  applied (`HIDDEN`, RC13b-3); one of an object withdrawn because the event is
  cancelled here (`withdrawn`, review R14-2) is no deletion of the event (`WITHDRAWN`).
- An item the provider could not read (no draft, not deleted: tasks 14 and 15) is skipped
  (`UNREADABLE_REMOTE`). Each read item sets the event link's `lossy` (review R14-3).
- A copy (task 16, I17: its event link has `copy`) goes to `copies.pull_copy`: never an
  event, never a conflict. A new remote event whose UID names an event of another
  calendar she takes part in is linked to it as a copy (`copies.link_matched`).
- A new remote object that is another account's mirror copy (`RemoteItem.copy_mark`
  not this account's, review M10b-B-1: a team calendar two people link) is passed over
  (`FOREIGN_COPY`): its event lives here already, and taking it by its UID would make
  her event and that copy one object. A `two_way` link keeps a read item's text
  where there is room (`text_room.py`, review M10b-B-2, re-check RC-M10b-7).
"""

from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.sync import canonical, copies, remote_ids
from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.local import (
    HIDDEN,
    SKIPPED,
    Rows,
    Unreadable,
    delete_local,
    keep_conflict,
    rows_of,
    write_remote,
)
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState, LinkMode
from app.modules.calendars.sync.provider import RemoteItem
from app.modules.calendars.sync.reconcile import Action, Base, Local, Remote, decide
from app.modules.calendars.sync.repository import LinkInfo
from app.modules.calendars.sync.withdrawal import hold_copies

FOREIGN_COPY = "skipped_foreign_copy"

UNREADABLE = "skipped_unreadable"
UNREADABLE_REMOTE = "skipped_unreadable_remote"
WITHDRAWN = "withdrawn_kept"
CONFLICT_KEPT = "conflict_kept"  # the losing local version kept (a metric kind)


async def apply_item(
    r: Round, session: AsyncSession, actor: Actor, link: LinkInfo, item: RemoteItem
) -> None:
    if item.draft is None and not item.deleted:  # the provider could not read it
        r.counts[SKIPPED] += 1
        r.counts[UNREADABLE_REMOTE] += 1
        return
    repo = EventLinkRepository(session, r.org_id)
    busy_only = link.mode == LinkMode.BUSY_ONLY
    known = await repo.event_link(link.id, item.remote_id)
    if known is not None and known.copy:
        await copies.pull_copy(r, session, actor, known, item)
        return
    if known is None and await copies.link_matched(r, session, actor, link, item):
        return
    if known is None and item.copy_mark not in (None, remote_ids.owner_mark(r.account_id)):
        r.counts[SKIPPED] += 1
        r.counts[FOREIGN_COPY] += 1
        return
    rows = None
    if known is not None:
        mine = or_(CalendarEvent.id == known.event_id, CalendarEvent.series_id == known.event_id)
        await hold_copies(session, r.org_id, mine)  # before the event (RC16-2)
        try:
            rows = await rows_of(session, actor, known.event_id, busy_only=busy_only)
        except Unreadable:
            r.counts[SKIPPED] += 1
            r.counts[UNREADABLE] += 1
            return
    draft = item.draft
    if draft is not None and busy_only:
        draft = canonical.busy_draft(draft)
    remote = Remote(
        item.etag,
        canonical.draft_hash(draft, busy_only=busy_only) if draft is not None else None,
        item.deleted,
    )
    if known is not None and item.draft is not None:
        known.lossy = item.lossy
        await r.texts.keep_read(session, link.mode, known, item.text)
    if known is not None and known.withdrawn and item.deleted and rows is not None:
        r.counts[WITHDRAWN] += 1  # our own deletion of an event cancelled here
        return
    local = None if known is None else Local(rows.hash if rows else None, deleted=rows is None)
    ours = _echo(known, rows, remote) or _half_sent(known, rows, remote)
    action = Action.PUSH if ours else decide(_base(known), local, remote)
    r.counts[action.value] += 1
    if action in (Action.PULL, Action.CONFLICT_REMOTE_WINS) and not item.deleted:
        written = await write_remote(session, actor, link, known, item, r.counts, r.texts)
        if written and action is Action.CONFLICT_REMOTE_WINS and rows is not None:
            await keep_conflict(session, actor, r.account_id, rows, remote_deleted=False)
            r.counts[CONFLICT_KEPT] += 1
    elif action in (Action.DELETE_LOCAL, Action.CONFLICT_REMOTE_WINS):
        assert known is not None
        if not await delete_local(session, actor, known.event_id):
            r.counts[SKIPPED] += 1
            r.counts[HIDDEN] += 1
            return
        if rows is not None and action is Action.CONFLICT_REMOTE_WINS:
            await keep_conflict(session, actor, r.account_id, rows, remote_deleted=True)
            r.counts[CONFLICT_KEPT] += 1
    elif action in (Action.PUSH, Action.DELETE_REMOTE):
        assert known is not None  # never reconciled and absent remotely: not in a read
        if action is Action.PUSH and not item.deleted:
            known.etag = item.etag  # unchanged there: sent `If-Match` this one
        _mark(known)
    elif known is not None:
        await _settle(repo, known, item, rows)


def _base(known: CalendarEventLink | None) -> Base | None:
    if known is None or known.content_hash is None:
        return None
    return Base(known.content_hash, known.etag)


def _echo(known: CalendarEventLink | None, rows: Rows | None, remote: Remote) -> bool:
    """Our own send whose answer was lost, read back (never reconciled, under the
    remote id formed here) and changed here since: the local state goes out."""
    return (
        known is not None
        and known.content_hash is None
        and rows is not None
        and not remote.deleted
        and remote.content_hash != rows.hash
        and known.remote_id == CalendarEventLink.remote_id_for(known.event_id, known.generation)
    )


def _half_sent(known: CalendarEventLink | None, rows: Rows | None, remote: Remote) -> bool:
    """A send that did not finish (review R14-1): the remote state holds part of our
    own write, so the local state goes out again under the remote ETag."""
    return known is not None and known.partial and rows is not None and not remote.deleted


def _mark(known: CalendarEventLink) -> None:
    if known.state != EventLinkState.PENDING:
        known.state = EventLinkState.DIRTY
    known.version += 1


async def _settle(
    repo: EventLinkRepository, known: CalendarEventLink, item: RemoteItem, rows: Rows | None
) -> None:
    """Nothing to do: both sides agree, or both are gone (then the local tombstone
    goes too: the provider holds the deletion)."""
    if item.deleted or rows is None:
        event_id = known.event_id
        await repo.delete_event_link(known)
        await repo.purge_tombstones(event_id, with_series=True)
        return
    known.etag = item.etag
    if known.content_hash != rows.hash:
        known.content_hash = rows.hash
        known.state = EventLinkState.SYNCED
        known.version += 1
