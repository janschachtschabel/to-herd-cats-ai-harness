"""A calendar provider in memory (plan M10 task 13b): fulfils `SyncProvider` as Google
and CalDAV will (tasks 14 and 15), with knobs for what the engine must survive.

- Remote calendars hold objects by remote id; every change raises the calendar's
  change counter, and a token is `t<counter>`: `changes` from a token lists what
  changed after it (deletions too), from no token every live object (a full read),
  `page_size` at a time, the next token on the last page. `expire(calendar)` makes
  every token of it expired (`TokenExpired`, Google's 410).
- `put` with no ETag creates; an id already held is written over, never doubled (as a
  provider does after reading its own earlier object); a deleted id is never taken
  again (`RemoteIdGone`, as Google). With an ETag it must match (`PreconditionFailed`).
- The remote side changes through `add`, `edit`, `rewrite` (a new ETag over the same
  content), `remove`.
- `fail(call, error)` makes the next calls of that name raise; `calls` records every
  call by name, `accesses` the `Access` each was given, `in_flight`/`most_at_once` how
  many ran at once; `gate` (an `asyncio.Event`), when set up, holds every call until
  it is set; `before_call` runs first in every call (a test's check).
"""

import asyncio
import itertools
from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace

from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.sync.canonical import draft_hash
from app.modules.calendars.sync.provider import (
    Access,
    Changes,
    LinkState,
    OutItem,
    PreconditionFailed,
    RemoteCalendar,
    RemoteIdGone,
    RemoteItem,
    Stored,
    TokenExpired,
)


@dataclass
class FakeObject:
    draft: EventDraft | None
    etag: str
    changed: int
    deleted: bool = False
    organiser_is_self: bool = True
    is_copy: bool = False


@dataclass
class FakeCalendar:
    name: str
    writable: bool = True
    objects: dict[str, FakeObject] = field(default_factory=dict)
    counter: int = 0
    expired_below: int = 0  # tokens below this counter are expired


class FakeCalendarProvider:
    def __init__(self, page_size: int = 50) -> None:
        self.page_size = page_size
        self.remote: dict[str, FakeCalendar] = {}
        self.calls: list[str] = []
        self.accesses: list[Access] = []
        self.creates = 0  # objects made (never counting a write over a held id)
        self.in_flight = 0
        self.most_at_once = 0
        self.gate: asyncio.Event | None = None
        self.before_call: Callable[[str], Awaitable[None]] | None = None
        self._failures: dict[str, list[Exception]] = defaultdict(list)
        self._etags = itertools.count(1)
        self._ids = itertools.count(1)

    # -- the remote side --------------------------------------------------------

    def calendar(self, remote_id: str, name: str = "Extern", writable: bool = True) -> None:
        self.remote[remote_id] = FakeCalendar(name, writable)

    def _touch(self, cal: FakeCalendar) -> int:
        cal.counter += 1
        return cal.counter

    def add(
        self,
        calendar: str,
        draft: EventDraft,
        *,
        remote_id: str | None = None,
        organiser_is_self: bool = True,
        is_copy: bool = False,
    ) -> str:
        cal = self.remote[calendar]
        rid = remote_id or f"remote-{next(self._ids)}"
        cal.objects[rid] = FakeObject(
            draft, self._etag(), self._touch(cal), False, organiser_is_self, is_copy
        )
        return rid

    def edit(self, calendar: str, remote_id: str, draft: EventDraft) -> None:
        cal = self.remote[calendar]
        obj = cal.objects[remote_id]
        obj.draft, obj.etag, obj.changed = draft, self._etag(), self._touch(cal)

    def rewrite(self, calendar: str, remote_id: str) -> None:
        """A new ETag over the same content (a server that rewrote the object)."""
        cal = self.remote[calendar]
        obj = cal.objects[remote_id]
        obj.etag, obj.changed = self._etag(), self._touch(cal)

    def remove(self, calendar: str, remote_id: str) -> None:
        cal = self.remote[calendar]
        obj = cal.objects[remote_id]
        obj.deleted, obj.draft, obj.etag, obj.changed = True, None, self._etag(), self._touch(cal)

    def expire(self, calendar: str) -> None:
        cal = self.remote[calendar]
        cal.expired_below = cal.counter + 1

    def live(self, calendar: str) -> dict[str, EventDraft]:
        return {
            rid: obj.draft
            for rid, obj in self.remote[calendar].objects.items()
            if not obj.deleted and obj.draft is not None
        }

    def fail(self, call: str, *errors: Exception) -> None:
        self._failures[call].extend(errors)

    def _etag(self) -> str:
        return f'"{next(self._etags)}"'

    # -- SyncProvider -------------------------------------------------------------

    async def _enter(self, name: str, access: Access) -> None:
        self.calls.append(name)
        self.accesses.append(access)
        self.in_flight += 1
        self.most_at_once = max(self.most_at_once, self.in_flight)
        try:
            if self.before_call is not None:
                await self.before_call(name)
            if self.gate is not None:
                await self.gate.wait()
            if self._failures[name]:
                raise self._failures[name].pop(0)
        except BaseException:
            self.in_flight -= 1
            raise

    def _leave(self) -> None:
        self.in_flight -= 1

    async def calendars(self, access: Access) -> list[RemoteCalendar]:
        await self._enter("calendars", access)
        self._leave()
        return [RemoteCalendar(rid, c.name, c.writable) for rid, c in self.remote.items()]

    async def changes(self, access: Access, link: LinkState, page: str | None) -> Changes:
        await self._enter("changes", access)
        try:
            cal = self.remote[link.remote_id]
            since = 0
            if link.sync_token is not None:
                since = int(link.sync_token[1:])
                if since < cal.expired_below:
                    raise TokenExpired()
            ordered = sorted(
                (rid, obj)
                for rid, obj in cal.objects.items()
                if (obj.changed > since if link.sync_token else not obj.deleted)
            )
            start = int(page or 0)
            chunk = ordered[start : start + self.page_size]
            items = [
                RemoteItem(rid, o.etag, o.draft, o.deleted, o.organiser_is_self, o.is_copy)
                for rid, o in chunk
            ]
            if start + self.page_size < len(ordered):
                return Changes(items, next_page=str(start + self.page_size))
            return Changes(items, next_token=f"t{cal.counter}")
        finally:
            self._leave()

    async def put(
        self, access: Access, link: LinkState, item: OutItem, *, etag: str | None
    ) -> Stored:
        await self._enter("put", access)
        try:
            cal = self.remote[link.remote_id]
            obj = cal.objects.get(item.remote_id)
            if obj is not None and obj.deleted:
                raise RemoteIdGone()
            if etag is not None and (obj is None or obj.etag != etag):
                raise PreconditionFailed()
            if obj is None:
                self.creates += 1
                obj = FakeObject(item.draft, self._etag(), self._touch(cal))
                cal.objects[item.remote_id] = obj
            else:
                obj.draft, obj.etag, obj.changed = item.draft, self._etag(), self._touch(cal)
            obj.organiser_is_self = item.organiser_is_self
            return Stored(item.remote_id, obj.etag, draft_hash(item.draft))
        finally:
            self._leave()

    async def delete(
        self, access: Access, link: LinkState, remote_id: str, *, etag: str | None
    ) -> None:
        await self._enter("delete", access)
        try:
            cal = self.remote[link.remote_id]
            obj = cal.objects.get(remote_id)
            if obj is None or obj.deleted:
                return
            if etag is not None and obj.etag != etag:
                raise PreconditionFailed()
            self.remove(link.remote_id, remote_id)
        finally:
            self._leave()


def retitled(draft: EventDraft, title: str) -> EventDraft:
    return replace(draft, content=replace(draft.content, title=title))
