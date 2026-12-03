"""What one send of a `two_way` link reads, in its short transaction, and how it is
decided (`push.py` sends it; plan M10 decision 14, task 13b, review R14-1/2/3,
re-check RC13b-2).

- The hash decides, never the version (M5): `reconcile.decide` against the base the
  event link holds; a `pending` link whose row is gone is deleted remotely (a lost
  answer may have made it); a send that did not finish (`partial`) goes again; a
  known object with no ETag is never written over (`REMOTE_REFUSED`); a row whose
  stored series no longer reads is skipped (`UNREADABLE`).
- A withdrawn object is made anew under the next generation (`renamed`) when the
  event takes place again (no longer cancelled, review R14-2) or, for a copy, has
  changed since (`copies.takes_place_again`).
- Copies (task 16, `copies.py`): a copy is read as `copies.copy_rows` gives it; one no
  longer due is withdrawn right there (`copies.withdraw`: its remote object kept to
  delete, its event link gone, before anything is sent, review R16-2) and the round's
  last `remote_deletions.work_off` deletes it; a remote event linked by its UID (not
  ours) is never sent: it is kept while she takes part, else its event link goes
  (`copies.settle_linked`).
"""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.ical.drafts import Status
from app.modules.calendars.sync import copies, remote_ids
from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.local import SKIPPED, Rows, Unreadable, rows_of
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState
from app.modules.calendars.sync.provider import OutItem
from app.modules.calendars.sync.reconcile import Action, Base, Local, decide
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository
from app.modules.calendars.sync.repository import LinkInfo

UNREADABLE = "skipped_unreadable"
WITHDRAWN = "copy_no_longer_due"
# A link with a remote object but no ETag (a refused `If-Match` whose full read did not
# take the remote state: the import refused it, or it is too old): given up, task 13c
# shows it.
REMOTE_REFUSED = "calendar_sync.remote_refused"


@dataclass(frozen=True, slots=True)
class Out:
    """What a send needs, read in its transaction."""

    action: Action
    event_id: uuid.UUID
    remote_id: str
    etag: str | None
    version: int
    item: OutItem | None
    hash: bytes | None
    copy: bool = False


async def _rows(
    r: Round, session: AsyncSession, link: LinkInfo, known: CalendarEventLink
) -> Rows | None:
    """The event as it goes (a copy as `copies.copy_rows` gives it); `Unreadable`."""
    actor = await r.actor(session)
    if known.copy:
        target = link.calendar_id if link.copy_target else None
        return await copies.copy_rows(session, actor, known.event_id, target=target)
    return await rows_of(session, actor, known.event_id, busy_only=False)


def _again(known: CalendarEventLink, rows: Rows) -> bool:
    """A withdrawn object to be made anew: a copy changed since, an event no longer
    cancelled (review R14-2)."""
    if known.copy:
        return copies.takes_place_again(known, rows)
    return rows.draft.content.status != Status.CANCELLED


async def read(r: Round, link: LinkInfo, event_link_id: uuid.UUID) -> Out | None:
    async with r.write() as session:
        repo = EventLinkRepository(session, r.org_id)
        known = await repo.event_link_by_id(event_link_id, text=True)
        if known is None or known.state == EventLinkState.SYNCED:
            return None
        if known.copy and not copies.ours(known):  # linked by its UID: never sent
            await copies.settle_linked(session, await r.actor(session), repo, known)
            return None
        try:
            rows = await _rows(r, session, link, known)
        except Unreadable:
            r.counts[SKIPPED] += 1
            r.counts[UNREADABLE] += 1
            r.left.add(known.event_id)
            return None
        if known.copy and rows is None:
            await copies.withdraw(session, r.org_id, link, r.account_id, known)
            r.counts[WITHDRAWN] += 1
            return None
        if known.withdrawn and rows is not None and _again(known, rows):
            await renamed(session, r, link, known)  # made anew
        base = Base(known.content_hash, known.etag) if known.content_hash else None
        local = Local(rows.hash) if rows else Local(None, deleted=True)
        action = decide(base, local, None)
        if action is Action.NOTHING and known.state == EventLinkState.PENDING and rows is None:
            action = Action.DELETE_REMOTE  # a lost answer may have made it remotely
        if known.partial and rows is not None:
            action = Action.PUSH  # a send that did not finish goes again (R14-1)
        if action is Action.PUSH and base is not None and known.etag is None:
            if not known.withdrawn:
                r.counts[REMOTE_REFUSED] += 1  # never written over without `If-Match`
                r.left.add(known.event_id)
                return None
        item = None
        if rows is not None:
            mine = known.organiser_is_self and not known.lossy
            owner = remote_ids.owner_mark(r.account_id) if known.copy else None
            item = OutItem(known.remote_id, rows.draft, mine, known.copy, owner, known.remote_text)
        if action is Action.PUSH:
            known.partial = True
        return Out(
            action,
            known.event_id,
            known.remote_id,
            known.etag,
            known.version,
            item,
            rows.hash if rows else None,
            known.copy,
        )


async def renamed(
    session: AsyncSession, r: Round, link: LinkInfo, known: CalendarEventLink
) -> None:
    """The next generation's remote id (`remote_ids.formed`), nothing reconciled under
    it yet; the account's kept deletion of that id goes (review M10b-A-1)."""
    known.generation += 1
    known.remote_id = remote_ids.formed(known, r.account_id)
    known.etag, known.content_hash = None, None
    known.withdrawn = False
    known.state = EventLinkState.PENDING
    known.version += 1
    kept = RemoteDeletionRepository(session, r.org_id)
    await kept.forget_remote(r.account_id, link.remote_id, [known.remote_id])
