"""Sending a `two_way` link's local changes (plan M10 decision 14, task 13b).

- Candidates: event links `pending` (made here, not yet confirmed) or `dirty` (marked
  by the outbox handler or a read), and the calendar's events with no event link yet
  (made here: their remote id is formed and committed as `pending` **before** the
  first send, so a send whose answer was lost meets the same id again and nothing is
  made twice, I13). At most `PUSH_BATCH` a round; more: `Round.more`.
- Each: read in a short transaction (the hash decides, never the version, M5), sent
  with no transaction open (`If-Match` the base ETag; a create without), the answer
  kept in a transaction of its own: the ETag and the hash sent become the base, the
  link `synced` unless it was marked again meanwhile (its `version` rose: `dirty`).
- `RemoteIdGone` (the provider never takes the id again): the generation rises, a
  new id is formed and committed, and the event is sent once more as new.
- `PreconditionFailed`: the remote object changed meanwhile; the link stays `dirty`
  and the next read decides (a conflict if both changed).
- A local deletion goes out as a delete (also of an object a lost answer may have
  made); then its tombstone goes outright, with the link (re-check M10a: a linked
  calendar keeps no tombstone once the provider holds the deletion).
"""

import uuid
from dataclasses import dataclass

from app.modules.calendars.sync.context import Round
from app.modules.calendars.sync.local import rows_of
from app.modules.calendars.sync.models import CalendarEventLink, EventLinkState, LinkMode
from app.modules.calendars.sync.provider import (
    LinkState,
    OutItem,
    PreconditionFailed,
    RemoteIdGone,
    Stored,
)
from app.modules.calendars.sync.reconcile import Action, Base, Local, decide
from app.modules.calendars.sync.repository import LinkInfo, SyncRepository

PUSH_BATCH = 200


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
    async with r.write() as session:
        repo = SyncRepository(session, r.org_id)
        ids = await repo.to_push(link.id, PUSH_BATCH)
        for event_id in await repo.unlinked(link.id, link.calendar_id, PUSH_BATCH - len(ids)):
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
        known = await SyncRepository(session, r.org_id).event_link_by_id(event_link_id)
        if known is None or known.state == EventLinkState.SYNCED:
            return None
        rows = await rows_of(session, r.org_id, known.event_id, busy_only=False)
        base = Base(known.content_hash, known.etag) if known.content_hash else None
        local = Local(rows.hash) if rows else Local(None, deleted=True)
        action = decide(base, local, None)
        if action is Action.NOTHING and known.state == EventLinkState.PENDING and rows is None:
            action = Action.DELETE_REMOTE  # a lost answer may have made it remotely
        item = None
        if rows is not None:
            item = OutItem(known.remote_id, rows.draft, known.organiser_is_self)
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
    state = LinkState(link.remote_id, link.sync_token, link.time_zone)
    if out.action is Action.PUSH:
        assert out.item is not None
        try:
            sent = await _put(r, state, event_link_id, out)
        except PreconditionFailed:
            r.counts["precondition_failed"] += 1
            return
        if sent is not None:
            await _sent(r, event_link_id, *sent)
        return
    if out.action is Action.DELETE_REMOTE:
        try:
            await r.provider.delete(r.access, state, out.remote_id, etag=out.etag)
        except PreconditionFailed:  # changed remotely meanwhile: the deletion stands
            await r.provider.delete(r.access, state, out.remote_id, etag=None)
    await _settled(r, event_link_id, out)


async def _put(
    r: Round, state: LinkState, event_link_id: uuid.UUID, out: Out
) -> tuple[Out, Stored] | None:
    assert out.item is not None
    try:
        return out, await r.provider.put(r.access, state, out.item, etag=out.etag)
    except RemoteIdGone:
        renamed = await _new_generation(r, event_link_id, out)
        if renamed is None or renamed.item is None:
            return None
        r.counts["new_generation"] += 1
        return renamed, await r.provider.put(r.access, state, renamed.item, etag=None)


async def _new_generation(r: Round, event_link_id: uuid.UUID, out: Out) -> Out | None:
    async with r.write() as session:
        known = await SyncRepository(session, r.org_id).event_link_by_id(event_link_id)
        if known is None or known.version != out.version:
            return None  # changed meanwhile: the next round sends it
        known.generation += 1
        known.remote_id = CalendarEventLink.remote_id_for(known.event_id, known.generation)
        known.etag, known.content_hash = None, None
        known.state = EventLinkState.PENDING
        known.version += 1
        assert out.item is not None
        item = OutItem(known.remote_id, out.item.draft, out.item.organiser_is_self)
        return Out(out.action, out.event_id, known.remote_id, None, known.version, item, out.hash)


async def _sent(r: Round, event_link_id: uuid.UUID, out: Out, stored: Stored) -> None:
    async with r.write() as session:
        repo = SyncRepository(session, r.org_id)
        known = await repo.event_link_by_id(event_link_id)
        if known is None:
            return
        known.remote_id = stored.remote_id
        known.etag = stored.etag
        known.content_hash = out.hash
        known.state = (
            EventLinkState.SYNCED if known.version == out.version else EventLinkState.DIRTY
        )
        known.version += 1
        await repo.purge_tombstones(out.event_id)  # deleted occurrences went as EXDATEs
    r.counts["pushed"] += 1


async def _settled(r: Round, event_link_id: uuid.UUID, out: Out) -> None:
    """Nothing to send, or a deletion sent: the link is synced, or gone with the
    event's tombstone."""
    async with r.write() as session:
        repo = SyncRepository(session, r.org_id)
        known = await repo.event_link_by_id(event_link_id)
        if known is None or known.version != out.version:
            return
        if out.item is None:  # deleted here
            await repo.delete_event_link(known)
            await repo.purge_tombstones(out.event_id, with_series=True)
            return
        known.state = EventLinkState.SYNCED
        known.version += 1
