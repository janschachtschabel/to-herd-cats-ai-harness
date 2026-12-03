"""Reading a link's remote changes into its calendar (plan M10 decisions 13 and 14,
task 13b).

- Page by page from the link's token (`provider.changes`, never in a transaction,
  through `Round.call`'s time limit); each page is written in one transaction of its
  own behind the import's write gate (`import_gate.writing`, as the subscriptions'
  loop), the new token with the last page (M6). A round reads at most
  `PAGES_PER_ROUND` pages of a link (review R13b-2): it keeps the next page
  (`calendar_link.sync_page`), sends nothing for the link and is due again at once
  (`Round.more`); the next round goes on there. A page or token longer than its
  column ends the read as a failure (`TOKEN_TOO_LONG`).
- An expired token (`TokenExpired`, Google's 410), also of a kept page, forgets both
  and reads everything (a full read). A full read keeps events that end at most 12
  months back and series still running (`MAX_AGE`; older ones are counted,
  `too_old`, not stored); each page notes what it met (`met_in_read`, the link's
  `full_reads`), and once its last page is written every reconciled event it did not
  meet counts as deleted remotely, also when the read took several rounds; nothing is
  ever made twice (matched by remote id).
- Each item in a savepoint of its own (review R13b-3): one the database refuses for
  its data (`IntegrityError`, `DataError`) is counted `skipped` (`REJECTED`) and the
  page goes on; any other database error fails the page (RC13b-4); a remote id or ETag
  longer than its column is skipped before (`TOO_LONG`), and in a full read still
  counts as met (RC13b-1). What an item decides and writes: `pull_item.apply_item`
  (a copy this system wrote, known by its event link, never becomes an event here,
  task 16).
- A link over `MAX_LINK_EVENTS` events turns `too_large`: the page that would pass it
  writes nothing, the calendar stays as it is and is no longer read; its person is
  told (`telling.tell`, task 13c). So does a link whose provider says its listing is
  too large to read (`TooLarge`, CalDAV's byte cap, review R15-11; `LISTING_TOO_LARGE`).
- An item the provider could not read (no draft, not deleted; tasks 14 and 15) is
  counted (`pull_item.UNREADABLE_REMOTE`) and never applied; a full read still counts
  it as met, never taken as gone. What the provider counts of a page
  (`Changes.counts`, by code: what it passed over, left or bounded) is added to the
  round's counts. A remote
  calendar the provider no longer has (`CalendarGone`, R14-10) turns that link alone
  `gone` (no longer read, its person told); a list the provider refuses (`Refused`)
  leaves the link for this round; neither stops the account.
- An item that asks to be read again (`Round.read_again`: a copy's decline met a
  concurrent write, review R16-4) lets the rest of its page be written, then the link
  forgets its token and page: the next round, due at once, reads it whole and meets the
  item again. Nothing is sent for the link this round.
"""

from datetime import timedelta

from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.errors import AppError
from app.modules.calendars import event_times, import_gate
from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.import_plan import times_of
from app.modules.calendars.recurrence import SeriesInvalid
from app.modules.calendars.sync import models
from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.local import SKIPPED
from app.modules.calendars.sync.models import CalendarLink, LinkStatus
from app.modules.calendars.sync.provider import (
    CalendarGone,
    Changes,
    LinkState,
    Refused,
    RemoteItem,
    TokenExpired,
    TooLarge,
    Unavailable,
)
from app.modules.calendars.sync.pull_item import apply_item
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository
from app.modules.calendars.sync.telling import tell

MAX_AGE = timedelta(days=365)
PAGES_PER_ROUND = 50
TOKEN_TOO_LONG = "calendar_sync.token_too_long"  # noqa: S105 (a code, not a secret)
TOO_LONG = "skipped_too_long"
REJECTED = "skipped_rejected"
LISTING_TOO_LARGE = "listing_too_large"  # its listing passes the byte cap (R15-11)


async def pull_link(r: Round, link: LinkInfo) -> bool:
    """Reads the link's changes; False when nothing is to be sent for it this round:
    it turned too large, is gone, or its read goes on next round."""
    token, page = link.sync_token, link.sync_page
    for _ in range(PAGES_PER_ROUND):
        state = LinkState(link.remote_id, token, link.time_zone, r.identity)
        try:
            changes = await r.call(r.provider.changes(r.access, state, page))
        except CalendarGone as gone:
            await _gone(r, link)
            r.counts[gone.code] += 1
            return False
        except Refused as refused:
            r.counts[refused.code] += 1
            return False
        except TokenExpired:
            if token is None and page is None:
                raise
            await _forget_token(r, link)
            token, page = None, None
            r.counts["full_read"] += 1
            continue
        except TooLarge:
            r.counts[LISTING_TOO_LARGE] += 1
            async with r.write() as session:
                row = await SyncRepository(session, r.org_id).link(link.id)
                if row is not None:
                    await _too_large(r, session, row)
            return False
        r.counts.update(changes.counts)  # what the provider passed over, left or bounded
        if any(len(t or "") > models.TOKEN_MAX for t in (changes.next_page, changes.next_token)):
            raise Unavailable(TOKEN_TOO_LONG)
        async with import_gate.writing().slot(), r.write() as session:
            full, first = token is None, page is None
            if not await _apply(r, session, link, changes, full=full, first=first):
                return False
        if changes.next_page is None:
            return True
        page = changes.next_page
    r.more = True
    return False


async def _too_large(r: Round, session: AsyncSession, row: CalendarLink) -> None:
    row.state = LinkStatus.TOO_LARGE
    row.version += 1
    r.counts["too_large"] += 1
    await tell(session, r.org_id, r.user_id, r.account_id)


async def _gone(r: Round, link: LinkInfo) -> None:
    async with r.write() as session:
        row = await SyncRepository(session, r.org_id).link(link.id)
        if row is not None and row.state != LinkStatus.GONE:
            row.state = LinkStatus.GONE
            row.version += 1
            await tell(session, r.org_id, r.user_id, r.account_id)


async def _forget_token(r: Round, link: LinkInfo) -> None:
    async with r.write() as session:
        row = await SyncRepository(session, r.org_id).link(link.id)
        if row is not None:
            row.sync_token, row.sync_page = None, None


def _fits(item: RemoteItem) -> bool:
    return len(item.remote_id) <= models.REMOTE_ID_MAX and len(item.etag or "") <= models.ETAG_MAX


async def _apply(
    r: Round,
    session: AsyncSession,
    link: LinkInfo,
    changes: Changes,
    *,
    full: bool,
    first: bool,
) -> bool:
    """One page in the caller's transaction; False when the link turned too large or
    is to be read again (`Round.read_again`)."""
    repo = EventLinkRepository(session, r.org_id)
    items = changes.items
    fitting = [item for item in items if _fits(item)]
    r.counts[SKIPPED] += len(items) - len(fitting)
    r.counts[TOO_LONG] += len(items) - len(fitting)
    known = await repo.known(link.id, [item.remote_id for item in fitting])
    new = sum(1 for item in fitting if item.remote_id not in known and not item.deleted)
    row = await SyncRepository(session, r.org_id).link(link.id)
    if row is None:
        return False
    if new and await repo.count(link.id) + new > models.MAX_LINK_EVENTS:
        await _too_large(r, session, row)
        return False
    if full and first:
        row.full_reads += 1
    read = row.full_reads
    await session.flush()  # the link's row stays as it is through the items' savepoints
    actor = await r.actor(session)
    for item in fitting:
        if full and item.draft is not None and _ended_long_ago(item.draft, r, link):
            r.counts["too_old"] += 1
            continue
        await _guarded(r, session, actor, link, item)
    if full:  # what it met (too old, skipped or refused alike) is not gone (RC13b-1)
        met = [item.remote_id for item in items if len(item.remote_id) <= models.REMOTE_ID_MAX]
        await repo.mark_met(link.id, met, read)
    if changes.next_page is None:
        if full:
            for gone in await repo.unmet(link.id, read):
                await _guarded(
                    r, session, actor, link, RemoteItem(gone.remote_id, None, deleted=True)
                )
        row.sync_token, row.sync_page = changes.next_token, None
    else:
        row.sync_page = changes.next_page
    if link.id in r.read_again:  # an item left for the next round (review R16-4)
        row.sync_token, row.sync_page = None, None
        r.more = True
        return False
    return True


async def _guarded(
    r: Round, session: AsyncSession, actor: Actor, link: LinkInfo, item: RemoteItem
) -> None:
    """One item in a savepoint: one the database refuses for its data (an integrity or
    data error) is skipped, not the page. Any other database error (a deadlock, a
    serialisation failure, a lost connection) fails the page, so its token does not
    move past the item and the next round reads it again (re-check RC13b-4)."""
    try:
        async with session.begin_nested():
            await apply_item(r, session, actor, link, item)
    except (IntegrityError, DataError):
        r.counts[SKIPPED] += 1
        r.counts[REJECTED] += 1


def _ended_long_ago(draft: EventDraft, r: Round, link: LinkInfo) -> bool:
    try:
        checked = event_times.check(times_of(draft.series), link.time_zone)
    except (AppError, SeriesInvalid, ValueError):
        return False  # the write counts what it cannot take
    until = checked.recurs_until
    return until is not None and until < r.clock.now() - MAX_AGE
