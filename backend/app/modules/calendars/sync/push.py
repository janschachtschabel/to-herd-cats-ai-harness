"""Sending a `two_way` link's local changes (plan M10 decision 14, task 13b).

- Candidates: event links `pending` (made here, not yet confirmed) or `dirty` (marked
  by the outbox handler or a read), and the calendar's events with no event link yet
  (made here: their remote id is formed and committed as `pending` **before** the
  first send, so a send whose answer was lost meets the same id again and nothing is
  made twice, I13). Only rows the account's person sees in full are sent (review
  R13b-1, `local.rows_of`): one she no longer sees so is deleted remotely like a row
  that is gone; one never sent stays here alone. At most `PUSH_BATCH` a round; more:
  `Round.more` (also when an event was marked again while it was sent, review
  R13b-10).
- Each: read in a short transaction (the hash decides, never the version, M5), sent
  with no transaction open (`If-Match` the base ETag; a create without), the answer
  kept in a transaction of its own: the ETag and the hash sent become the base, the
  link `synced` unless it was marked again meanwhile (its `version` rose: `dirty`).
- `RemoteIdGone` (the provider never takes the id again): the generation rises, a
  new id is formed and committed, and the event is sent once more as new.
- `PreconditionFailed`: the remote object changed meanwhile (or the server rewrote it
  unseen); the link stays `dirty`, forgets its base ETag and the link's token, so the
  next round reads everything, meets the object and decides (a conflict if both
  changed; its ETag taken if it did not, review R13b-9).
- A row whose stored series no longer reads is skipped (`Round.left`), never deleted
  remotely.
- A known remote object is never written over without `If-Match` (re-check RC13b-2):
  a reconciled link with no ETag (its full read did not take the remote state: the
  import refused it, or it was too old) is not sent; neither side is overwritten, it
  is given up (`Round.left`, counted `REMOTE_REFUSED`, the account not due at once
  for it); a later read that takes the remote state settles it.
- A local deletion goes out as a delete (also of an object a lost answer may have
  made); then its tombstone goes outright, with the link (re-check M10a: a linked
  calendar keeps no tombstone once the provider holds the deletion).
- Task 14's review: a send marks its link `partial` in the transaction that reads it,
  and only a complete answer clears it (R14-1): a send that broke off, or that the
  provider took only in part (`Stored.complete` False: the next round goes on at
  once) or with an occurrence left (`Stored.left`, counted by code), is sent again,
  never judged as a remote change. An object withdrawn because the event is
  cancelled here (`Stored.withdrawn`, R14-2) keeps no ETag; when the event takes
  place again it is made anew under the next generation id. A lossy read (R14-3)
  goes out like an event organised elsewhere (her answer and `busy` only). An event
  the provider refuses (`Refused`, R14-10) is given up this round (`Round.left`,
  counted by code) and the round goes on.
"""

import uuid
from dataclasses import dataclass

from app.modules.calendars.ical.drafts import Status
from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.local import SKIPPED, Unreadable, rows_of
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState, LinkMode
from app.modules.calendars.sync.provider import (
    LinkState,
    OutItem,
    PreconditionFailed,
    Refused,
    RemoteIdGone,
    Stored,
)
from app.modules.calendars.sync.reconcile import Action, Base, Local, decide
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository

UNREADABLE = "skipped_unreadable"
# A link with a remote object but no ETag (a refused `If-Match` whose full read did not
# take the remote state: the import refused it, or it is too old): given up, task 13c
# shows it.
REMOTE_REFUSED = "calendar_sync.remote_refused"

PUSH_BATCH = 200
REFUSED = "refused"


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


async def push_link(r: Round, link: LinkInfo) -> None:
    if link.mode != LinkMode.TWO_WAY:
        return
    r.pushed.append((link.id, link.calendar_id))
    async with r.write() as session:
        repo = EventLinkRepository(session, r.org_id)
        ids = await repo.to_push(link.id, PUSH_BATCH)
        actor = await r.actor(session)
        unlinked = await repo.unlinked(link.id, link.calendar_id, actor, PUSH_BATCH - len(ids))
        for event_id in unlinked:
            made = await repo.add_event_link(
                CalendarEventLink(
                    org_id=r.org_id,
                    link_id=link.id,
                    event_id=event_id,
                    remote_id=CalendarEventLink.remote_id_for(event_id, 0),
                    state=EventLinkState.PENDING,
                    version=1,
                )
            )
            ids.append(made.id)
    r.more = r.more or len(ids) >= PUSH_BATCH
    for event_link_id in ids:
        await push_one(r, link, event_link_id)


async def _read(r: Round, event_link_id: uuid.UUID) -> Out | None:
    async with r.write() as session:
        known = await EventLinkRepository(session, r.org_id).event_link_by_id(event_link_id)
        if known is None or known.state == EventLinkState.SYNCED:
            return None
        try:
            rows = await rows_of(session, await r.actor(session), known.event_id, busy_only=False)
        except Unreadable:
            r.counts[SKIPPED] += 1
            r.counts[UNREADABLE] += 1
            r.left.add(known.event_id)
            return None
        if known.withdrawn and rows is not None and rows.draft.content.status != Status.CANCELLED:
            _renamed(known)  # takes place again: made anew (review R14-2)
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
            item = OutItem(known.remote_id, rows.draft, mine)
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
        )


async def push_one(r: Round, link: LinkInfo, event_link_id: uuid.UUID) -> None:
    out = await _read(r, event_link_id)
    if out is None:
        return
    r.counts[f"out_{out.action.value}"] += 1
    state = LinkState(link.remote_id, link.sync_token, link.time_zone, r.identity)
    if out.action is Action.PUSH:
        assert out.item is not None
        try:
            sent = await _put(r, state, event_link_id, out)
        except Refused as refused:  # this event only (review R14-10)
            r.counts[REFUSED] += 1
            r.counts[refused.code] += 1
            r.left.add(out.event_id)
            return
        except PreconditionFailed:
            r.counts["precondition_failed"] += 1
            r.left.add(out.event_id)
            await _read_again(r, link, event_link_id)
            return
        if sent is not None:
            await _sent(r, event_link_id, *sent)
        return
    if out.action is Action.DELETE_REMOTE:
        try:
            await _delete(r, state, out)
        except Refused as refused:
            r.counts[REFUSED] += 1
            r.counts[refused.code] += 1
            r.left.add(out.event_id)
            return
    await _settled(r, event_link_id, out)


async def _delete(r: Round, state: LinkState, out: Out) -> None:
    try:
        await r.call(r.provider.delete(r.access, state, out.remote_id, etag=out.etag))
    except PreconditionFailed:  # changed remotely meanwhile: the deletion stands
        await r.call(r.provider.delete(r.access, state, out.remote_id, etag=None))


async def _put(
    r: Round, state: LinkState, event_link_id: uuid.UUID, out: Out
) -> tuple[Out, Stored] | None:
    assert out.item is not None
    try:
        return out, await r.call(r.provider.put(r.access, state, out.item, etag=out.etag))
    except RemoteIdGone:
        renamed = await _new_generation(r, event_link_id, out)
        if renamed is None or renamed.item is None:
            return None
        r.counts["new_generation"] += 1
        return renamed, await r.call(r.provider.put(r.access, state, renamed.item, etag=None))


async def _new_generation(r: Round, event_link_id: uuid.UUID, out: Out) -> Out | None:
    async with r.write() as session:
        known = await EventLinkRepository(session, r.org_id).event_link_by_id(event_link_id)
        if known is None or known.version != out.version:
            r.more = True
            return None  # changed meanwhile: the next round sends it
        _renamed(known)
        assert out.item is not None
        item = OutItem(known.remote_id, out.item.draft, out.item.organiser_is_self)
        return Out(out.action, out.event_id, known.remote_id, None, known.version, item, out.hash)


def _renamed(known: CalendarEventLink) -> None:
    """The next generation's remote id, nothing reconciled under it yet."""
    known.generation += 1
    known.remote_id = CalendarEventLink.remote_id_for(known.event_id, known.generation)
    known.etag, known.content_hash = None, None
    known.withdrawn = False
    known.state = EventLinkState.PENDING
    known.version += 1


async def _sent(r: Round, event_link_id: uuid.UUID, out: Out, stored: Stored) -> None:
    async with r.write() as session:
        repo = EventLinkRepository(session, r.org_id)
        known = await repo.event_link_by_id(event_link_id)
        if known is None:
            return
        known.remote_id = stored.remote_id
        known.etag = stored.etag
        known.withdrawn = stored.withdrawn
        if not stored.complete:  # the rest goes next round, at once (review R14-1)
            r.more = True
            known.state = EventLinkState.DIRTY
            known.version += 1
            r.counts["pushed_in_part"] += 1
            return
        known.content_hash = out.hash
        known.partial = bool(stored.left)
        r.counts.update(stored.left)
        if stored.left:
            r.left.add(out.event_id)  # sent again next round, not at once (R14-13)
        settled = known.version == out.version and not stored.left
        known.state = EventLinkState.SYNCED if settled else EventLinkState.DIRTY
        r.more = r.more or known.version != out.version  # marked again meanwhile
        known.version += 1
        await repo.purge_tombstones(out.event_id)  # deleted occurrences went as EXDATEs
    r.counts["pushed"] += 1


async def _settled(r: Round, event_link_id: uuid.UUID, out: Out) -> None:
    """Nothing to send, or a deletion sent: the link is synced, or gone with the
    event's tombstone."""
    async with r.write() as session:
        repo = EventLinkRepository(session, r.org_id)
        known = await repo.event_link_by_id(event_link_id)
        if known is None or known.version != out.version:
            r.more = r.more or known is not None
            return
        if out.item is None:  # deleted here
            await repo.delete_event_link(known)
            await repo.purge_tombstones(out.event_id, with_series=True)
            return
        known.state = EventLinkState.SYNCED
        known.partial = False
        known.version += 1


async def _read_again(r: Round, link: LinkInfo, event_link_id: uuid.UUID) -> None:
    """A refused `If-Match`: the base ETag and the link's token are forgotten, so the
    next round reads everything and meets the object (review R13b-9)."""
    async with r.write() as session:
        known = await EventLinkRepository(session, r.org_id).event_link_by_id(event_link_id)
        if known is not None:
            known.etag, known.partial = None, False  # nothing of ours was written
        row = await SyncRepository(session, r.org_id).link(link.id)
        if row is not None:
            row.sync_token, row.sync_page = None, None
