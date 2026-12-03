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
- Copies (task 16, `copies.py`): the account's copy target also takes the events
  `copies.due_for` names, each made `pending` like an event made here (`copy_ours`);
  how one is read for sending, and withdrawn once no longer due: `push_read.py`. No
  tombstone is purged for a copy (its event lives elsewhere).
- An event with addresses whose send is confirmed (its link `synced` from `pending` or
  `dirty`) is announced, ids only, so an open dialog reads its attendees' delivery
  again (review M10b-C-2, `_announce_sent`).
- What each send reads, and how it is decided: `push_read.py`.
"""

import uuid
from dataclasses import replace

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_writes import UPDATED, emit_change
from app.modules.calendars.sync import copies, remote_ids
from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.event_link_repository import EventLinkRepository
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState, LinkMode
from app.modules.calendars.sync.provider import (
    LinkState,
    PreconditionFailed,
    Refused,
    RemoteIdGone,
    Stored,
)
from app.modules.calendars.sync.push_read import Out, read, renamed
from app.modules.calendars.sync.reconcile import Action
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository

PUSH_BATCH = 200
REFUSED = "refused"


async def push_link(r: Round, link: LinkInfo) -> None:
    if link.mode != LinkMode.TWO_WAY:
        return
    r.pushed.append((link.id, link.calendar_id))
    async with r.write() as session:
        repo = EventLinkRepository(session, r.org_id)
        ids = await repo.to_push(link.id, PUSH_BATCH)
        actor = await r.actor(session)
        unlinked = await repo.unlinked(link.id, link.calendar_id, actor, PUSH_BATCH - len(ids))
        due: list[uuid.UUID] = []
        if link.copy_target:
            r.copied = True
            room = PUSH_BATCH - len(ids) - len(unlinked)
            due = await copies.due_for(session, actor, r.account_id, r.clock.now(), room)
            r.copies_found_all = room > 0 and len(due) < room  # none left (M10b-A-3)
        formed: list[str] = []
        for event_id, copy in [*((e, False) for e in unlinked), *((e, True) for e in due)]:
            made = await repo.add_event_link(
                CalendarEventLink(
                    org_id=r.org_id,
                    link_id=link.id,
                    event_id=event_id,
                    remote_id=(
                        remote_ids.copy_id(r.account_id, event_id, 0)
                        if copy
                        else CalendarEventLink.remote_id_for(event_id, 0)
                    ),
                    copy=copy,
                    copy_ours=copy,
                    state=EventLinkState.PENDING,
                    version=1,
                )
            )
            ids.append(made.id)
            formed.append(made.remote_id)
        kept = RemoteDeletionRepository(session, r.org_id)
        await kept.forget_remote(r.account_id, link.remote_id, formed)  # A-1
    r.more = r.more or len(ids) >= PUSH_BATCH
    for event_link_id in ids:
        await push_one(r, link, event_link_id)


async def push_one(r: Round, link: LinkInfo, event_link_id: uuid.UUID) -> None:
    out = await read(r, link, event_link_id)
    if out is None:
        return
    r.counts[f"out_{out.action.value}"] += 1
    state = LinkState(link.remote_id, link.sync_token, link.time_zone, r.identity)
    if out.action is Action.PUSH:
        assert out.item is not None
        try:
            sent = await _put(r, link, state, event_link_id, out)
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
    r: Round, link: LinkInfo, state: LinkState, event_link_id: uuid.UUID, out: Out
) -> tuple[Out, Stored] | None:
    assert out.item is not None
    try:
        return out, await r.call(r.provider.put(r.access, state, out.item, etag=out.etag))
    except RemoteIdGone:
        renamed = await _new_generation(r, link, event_link_id, out)
        if renamed is None or renamed.item is None:
            return None
        r.counts["new_generation"] += 1
        return renamed, await r.call(r.provider.put(r.access, state, renamed.item, etag=None))


async def _new_generation(
    r: Round, link: LinkInfo, event_link_id: uuid.UUID, out: Out
) -> Out | None:
    async with r.write() as session:
        known = await EventLinkRepository(session, r.org_id).event_link_by_id(event_link_id)
        if known is None or known.version != out.version:
            r.more = True
            return None  # changed meanwhile: the next round sends it
        await renamed(session, r, link, known)
        assert out.item is not None
        item = replace(out.item, remote_id=known.remote_id)
        return Out(
            out.action, out.event_id, known.remote_id, None, known.version, item, out.hash, out.copy
        )


async def _sent(r: Round, event_link_id: uuid.UUID, out: Out, stored: Stored) -> None:
    async with r.write() as session:
        repo = EventLinkRepository(session, r.org_id)
        known = await repo.event_link_by_id(event_link_id)
        if known is None:
            return
        known.remote_id = stored.remote_id
        known.etag = stored.etag
        known.withdrawn = stored.withdrawn
        known.remote_text = stored.text  # what the provider holds now (M10b-B-2)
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
        if settled and known.state != EventLinkState.SYNCED and not out.copy:
            await _announce_sent(r, session, out)
        known.state = EventLinkState.SYNCED if settled else EventLinkState.DIRTY
        r.more = r.more or known.version != out.version  # marked again meanwhile
        known.version += 1
        if not out.copy:
            await repo.purge_tombstones(out.event_id)  # deleted occurrences went as EXDATEs
    r.counts["pushed"] += 1


async def _announce_sent(r: Round, session: AsyncSession, out: Out) -> None:
    """An event with addresses now confirmed at the provider (review M10b-C-2): one
    `calendar_event.updated` with no fields (ids only), so whoever has it open reads its
    attendees again (`delivery` `pending` turns `provider`). Nothing changes here: a
    mark finds its hash unchanged."""
    if out.item is None or not out.item.draft.content.attendees:
        return
    event = await session.get(CalendarEvent, out.event_id)
    if event is not None and event.deleted_at is None:
        await emit_change(session, await r.actor(session), event, UPDATED, ())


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
