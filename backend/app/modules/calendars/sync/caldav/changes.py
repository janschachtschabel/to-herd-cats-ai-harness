"""Reading a CalDAV calendar's changes (plan M10 task 15, decision 13; RFC 6578 and
4791): `sync-collection` only, never a second way (decision 23).

One page = one `sync-collection` REPORT from the read's base token (None: every member)
plus one `calendar-multiget` of at most `PAGE_SIZE` changed members (their ETags and
data). The page state we keep (`Page`, JSON in `calendar_link.sync_page`) holds:
- `base`, the token the REPORT is asked from, and `first`, the token the first REPORT
  of this base answered: the read ends with `first` as the link's new token, so a
  change made while the read ran is reported again next time (never lost; read twice
  is harmless, matched by remote id);
- `after`, the last remote id taken: the next page takes the changed members after it
  in the order of their remote ids (a key, never an offset: a member that goes or
  comes meanwhile moves nothing else out of the read).
A REPORT the server truncates (RFC 6578 3.6: 507 for the request's own href) is read
to its end the same way, then the next base is the token it answered (a 507 that
names no member ends the read). A token the server no longer takes (403 or 409 with
`DAV:valid-sync-token`) is `TokenExpired` (the engine reads everything anew), as is a
kept page we cannot read; a server refusing the report `calendar_sync.
caldav_no_sync_collection`, one without a token `calendar_sync.caldav_no_sync_token`.

Members are judged by `hrefs.member`: one off the calendar's origin or path is passed
over and counted (`Changes.counts`: `href_on_another_host`, `href_outside`); hrefs
spelled otherwise name one member (one remote id). A member the server reports gone
(404, also in the multiget) is deleted; one whose data does not read as one series is
an item with no draft (counted and never applied by the engine). Data is parsed off
the event loop (`asyncio.to_thread`); her addresses are asked (`addresses`) only when
a page holds an ORGANIZER (`organiser_is_self`).
"""

import asyncio
import json
from collections import Counter
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

from app.modules.calendars.sync.caldav import hrefs, resources
from app.modules.calendars.sync.caldav.client import DavClient, check
from app.modules.calendars.sync.caldav_xml import (
    CALDAV,
    DAV,
    Multistatus,
    XmlRefused,
    error,
    multiget,
    multistatus,
    sync_collection,
)
from app.modules.calendars.sync.provider import (
    Changes,
    LinkState,
    RemoteItem,
    TokenExpired,
    Unavailable,
)

PAGE_SIZE = 100
NO_SYNC_COLLECTION = "calendar_sync.caldav_no_sync_collection"


@dataclass(frozen=True, slots=True)
class Page:
    base: str | None
    first: str | None = None
    after: str | None = None

    def dump(self) -> str:
        return json.dumps({"b": self.base, "f": self.first, "a": self.after}, separators=(",", ":"))

    @classmethod
    def load(cls, text: str) -> "Page":
        try:
            held = json.loads(text)
            values = (held["b"], held["f"], held["a"])
        except (ValueError, KeyError, TypeError):
            raise TokenExpired() from None
        if not all(v is None or isinstance(v, str) for v in values):
            raise TokenExpired()
        return cls(*values)


@dataclass(frozen=True, slots=True)
class _Member:
    etag: str | None
    deleted: bool


def _read(body: bytes) -> Multistatus:
    try:
        return multistatus(body)
    except XmlRefused as refused:
        raise Unavailable(refused.code) from None


async def _report(client: DavClient, collection: str, base: str | None) -> Multistatus:
    answer = await client.request("REPORT", collection, body=sync_collection(base), depth="0")
    if answer.status in (403, 409):
        found = error(answer.body)
        if found is not None and found.find(DAV, "valid-sync-token") is not None and base:
            raise TokenExpired()
        if found is not None and found.find(DAV, "supported-report") is not None:
            raise Unavailable(NO_SYNC_COLLECTION)
    return _read(check(answer, 207).body)


def _members(
    collection: str, found: Multistatus, counts: Counter[str]
) -> tuple[dict[str, _Member], bool]:
    members: dict[str, _Member] = {}
    truncated = False
    for response in found.responses:
        if hrefs.same(urljoin(collection, response.href), collection):
            truncated = truncated or response.status == 507
            continue
        try:
            segment = hrefs.member(collection, response.href)
        except hrefs.NotAMember as passed:
            counts[passed.reason] += 1
            continue
        gone = response.status == 404
        members[hrefs.remote_id(segment)] = _Member(response.text(DAV, "getetag"), gone)
    return members, truncated and bool(members)


async def read(
    client: DavClient,
    link: LinkState,
    page: str | None,
    addresses: Callable[[], Awaitable[set[str]]],
) -> Changes:
    collection = link.remote_id
    if not hrefs.within(collection, client.origins):
        raise Unavailable("calendar_sync.href_outside")
    state = Page.load(page) if page else Page(link.sync_token)
    found = await _report(client, collection, state.base)
    token = state.first or found.sync_token
    if not token:
        raise Unavailable("calendar_sync.caldav_no_sync_token")
    counts: Counter[str] = Counter()
    members, truncated = _members(collection, found, counts)
    ordered = sorted(r for r in members if state.after is None or r > state.after)
    chunk = ordered[:PAGE_SIZE]
    items = await _items(client, collection, link.time_zone, chunk, members, addresses)
    if len(ordered) > PAGE_SIZE:
        return Changes(items, next_page=Page(state.base, token, chunk[-1]).dump(), counts=counts)
    if truncated:
        return Changes(items, next_page=Page(token).dump(), counts=counts)
    return Changes(items, next_token=token, counts=counts)


async def _items(
    client: DavClient,
    collection: str,
    zone: str,
    chunk: list[str],
    members: dict[str, _Member],
    addresses: Callable[[], Awaitable[set[str]]],
) -> list[RemoteItem]:
    wanted = [r for r in chunk if not members[r].deleted]
    data: dict[str, tuple[str | None, bytes | None]] = {}
    if wanted:
        path = urlsplit(collection).path
        named = [path + hrefs.file_name(r) for r in wanted]
        answer = await client.request("REPORT", collection, body=multiget(named), depth="1")
        for response in _read(check(answer, 207).body).responses:
            try:
                remote = hrefs.remote_id(hrefs.member(collection, response.href))
            except hrefs.NotAMember:
                continue
            text = response.text(CALDAV, "calendar-data")
            gone = response.status == 404
            data[remote] = (None, None) if gone else (response.text(DAV, "getetag"), _bytes(text))
    parsed = await asyncio.to_thread(_parse, {r: d[1] for r, d in data.items() if d[1]}, zone)
    mine: set[str] | None = None
    if any(p.draft.organiser for p in parsed.values()):
        mine = await addresses()
    items: list[RemoteItem] = []
    for remote in chunk:
        member = members[remote]
        etag, body = data.get(remote, (member.etag, None))
        if member.deleted or (remote in data and body is None and etag is None):
            items.append(RemoteItem(remote, None, deleted=True))
            continue
        read = parsed.get(remote)
        if read is None:
            items.append(RemoteItem(remote, etag or member.etag))
            continue
        self_ = read.organiser_is_self if mine is None else resources.mine(read.draft, mine)
        items.append(RemoteItem(remote, etag or member.etag, read.draft, False, self_))
    return items


def _bytes(text: str | None) -> bytes | None:
    return text.encode() if text else None


def _parse(bodies: dict[str, bytes], zone: str) -> dict[str, resources.Read]:
    found: dict[str, resources.Read] = {}
    for remote, body in bodies.items():
        read = resources.from_ics(body, zone=zone, addresses=frozenset())
        if read is not None:
            found[remote] = read
    return found
