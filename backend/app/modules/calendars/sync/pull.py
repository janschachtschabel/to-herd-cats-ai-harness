"""Reading a link's remote changes into its calendar (plan M10 decisions 13 and 14,
task 13b).

- Page by page from the link's token (`provider.changes`, never in a transaction);
  each page is written in one transaction of its own, the new token with the last
  page (M6): a round cut off before it reads the same pages again, which change
  nothing the second time (events are matched by their remote id).
- An expired token (`TokenExpired`, Google's 410) forgets the token and reads
  everything (a full read). A full read keeps events that end at most 12 months back
  and series still running (`MAX_AGE`; older ones are counted, `too_old`, not stored)
  and, once its last page is written, treats every reconciled event it did not meet
  as deleted remotely; nothing is ever made twice (matched by remote id).
- Each item: `reconcile.decide` on the base (its event link), the local event and the
  remote item: pulled, deleted locally (outright, no tombstone), kept as a conflict
  first when both sides changed, or left for the push (its event link `dirty`). A
  new ETag over the same content only renews the ETag. Copies this system wrote
  (`is_copy`, task 16) never become events here.
- A link over `MAX_LINK_EVENTS` events turns `too_large`: the page that would pass it
  writes nothing, the calendar stays as it is and is no longer read.
"""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.errors import AppError
from app.modules.calendars import event_times
from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.import_plan import times_of
from app.modules.calendars.recurrence import SeriesInvalid
from app.modules.calendars.sync import canonical, models
from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.local import (
    Rows,
    delete_local,
    keep_conflict,
    rows_of,
    write_remote,
)
from app.modules.calendars.sync.models import (
    CalendarEventLink,
    EventLinkState,
    LinkMode,
    LinkStatus,
)
from app.modules.calendars.sync.provider import Changes, LinkState, RemoteItem, TokenExpired
from app.modules.calendars.sync.reconcile import Action, Base, Local, Remote, decide
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository

MAX_AGE = timedelta(days=365)


async def pull_link(r: Round, link: LinkInfo) -> bool:
    """Reads the link's changes; False when it turned too large or is gone (then
    nothing is sent either)."""
    token, page = link.sync_token, None
    seen: set[str] = set()
    while True:
        state = LinkState(link.remote_id, token, link.time_zone)
        try:
            changes = await r.provider.changes(r.access, state, page)
        except TokenExpired:
            if token is None:
                raise
            await _forget_token(r, link)
            token, page = None, None
            seen.clear()
            r.counts["full_read"] += 1
            continue
        async with r.write() as session:
            if not await _apply(r, session, link, changes, full=token is None, seen=seen):
                return False
        if changes.next_page is None:
            return True
        page = changes.next_page


async def _forget_token(r: Round, link: LinkInfo) -> None:
    async with r.write() as session:
        row = await SyncRepository(session, r.org_id).link(link.id)
        if row is not None:
            row.sync_token = None


async def _apply(
    r: Round,
    session: AsyncSession,
    link: LinkInfo,
    changes: Changes,
    *,
    full: bool,
    seen: set[str],
) -> bool:
    """One page in the caller's transaction; False when the link turned too large."""
    repo = SyncRepository(session, r.org_id)
    items = [item for item in changes.items if not item.is_copy]
    r.counts["copy"] += len(changes.items) - len(items)
    known = await repo.known(link.id, [item.remote_id for item in items])
    new = sum(1 for item in items if item.remote_id not in known and not item.deleted)
    row = await repo.link(link.id)
    if row is None:
        return False
    if new and await repo.count(link.id) + new > models.MAX_LINK_EVENTS:
        row.state = LinkStatus.TOO_LARGE
        r.counts["too_large"] += 1
        return False
    actor = await r.actor(session)
    for item in items:
        seen.add(item.remote_id)
        if full and item.draft is not None and _ended_long_ago(item.draft, r, link):
            r.counts["too_old"] += 1
            continue
        await apply_item(r, session, actor, link, item)
    if changes.next_page is None:
        if full:
            for gone in await repo.unseen(link.id, sorted(seen)):
                await apply_item(
                    r, session, actor, link, RemoteItem(gone.remote_id, None, deleted=True)
                )
        row.sync_token = changes.next_token
    return True


def _ended_long_ago(draft: EventDraft, r: Round, link: LinkInfo) -> bool:
    try:
        checked = event_times.check(times_of(draft.series), link.time_zone)
    except (AppError, SeriesInvalid, ValueError):
        return False  # the write counts what it cannot take
    until = checked.recurs_until
    return until is not None and until < r.clock.now() - MAX_AGE


async def apply_item(
    r: Round, session: AsyncSession, actor: Actor, link: LinkInfo, item: RemoteItem
) -> None:
    repo = SyncRepository(session, r.org_id)
    busy_only = link.mode == LinkMode.BUSY_ONLY
    known = await repo.event_link(link.id, item.remote_id)
    rows = None
    if known is not None:
        rows = await rows_of(session, r.org_id, known.event_id, busy_only=busy_only)
    draft = item.draft
    if draft is not None and busy_only:
        draft = canonical.busy_draft(draft)
    remote = Remote(
        item.etag,
        canonical.draft_hash(draft, busy_only=busy_only) if draft is not None else None,
        item.deleted,
    )
    base = _base(known)
    local = None if known is None else Local(rows.hash if rows else None, deleted=rows is None)
    action = decide(base, local, remote)
    r.counts[action.value] += 1
    if action is Action.CONFLICT_REMOTE_WINS and rows is not None:
        await keep_conflict(session, actor, r.account_id, rows, remote_deleted=item.deleted)
    if action in (Action.PULL, Action.CONFLICT_REMOTE_WINS) and not item.deleted:
        await write_remote(session, actor, link, known, item, r.counts)
    elif action in (Action.DELETE_LOCAL, Action.CONFLICT_REMOTE_WINS):
        assert known is not None
        await delete_local(session, actor, known.event_id)
    elif action in (Action.PUSH, Action.DELETE_REMOTE):
        assert known is not None  # never reconciled and absent remotely: not in a read
        _mark(known)
    elif known is not None:
        await _settle(repo, known, item, rows)


def _base(known: CalendarEventLink | None) -> Base | None:
    if known is None or known.content_hash is None:
        return None
    return Base(known.content_hash, known.etag)


def _mark(known: CalendarEventLink) -> None:
    if known.state != EventLinkState.PENDING:
        known.state = EventLinkState.DIRTY
    known.version += 1


async def _settle(
    repo: SyncRepository, known: CalendarEventLink, item: RemoteItem, rows: Rows | None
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
