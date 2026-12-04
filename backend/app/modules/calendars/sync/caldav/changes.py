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
spelled otherwise name one member (one remote id). A listing the byte cap cuts off is
`TooLarge` (the engine turns the link `too_large`, review R15-11).

The multiget is read for the members asked alone (review R15-1): any other member it
answers for is passed over (`MEMBER_NOT_ASKED`). Only a 404 or 410 says a member is gone
(also in the listing); any other status, an answer without both its ETag and its data,
or a member the answer leaves out is an item with no draft (`MEMBER_UNREADABLE`, R15-4),
as is one whose ETag breaks the header's rule (`ETAG_INVALID`, R15-7, `client.
etag_value`), and the event here stays. The page's bodies are read in one child process
under one budget (`ical_bounded.parse_many_bounded`: CPU time and memory limited,
cancelled with the provider call); a page it gives up on leaves every body unread
(`PAGE_UNREADABLE`), never deleted. The XML is read in a thread (`caldav_xml.
read_multistatus`); her addresses are asked (`addresses`) only when a page holds an
ORGANIZER (`organiser_is_self`).
"""

import json
from collections import Counter
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

from app.core.config import get_settings
from app.core.errors import ValidationFailed
from app.modules.calendars import ical_bounded
from app.modules.calendars.sync.caldav import hrefs, merge, resources
from app.modules.calendars.sync.caldav.client import DavClient, check, etag_value
from app.modules.calendars.sync.caldav_xml import (
    CALDAV,
    DAV,
    Multistatus,
    XmlRefused,
    multiget,
    read_error,
    read_multistatus,
    sync_collection,
)
from app.modules.calendars.sync.provider import (
    Changes,
    LinkState,
    RemoteItem,
    TokenExpired,
    TooLarge,
    Unavailable,
)

PAGE_SIZE = 100
NO_SYNC_COLLECTION = "calendar_sync.caldav_no_sync_collection"
GONE = frozenset({404, 410})
TOO_LARGE = frozenset({"calendar_sync.too_large", "calendar_sync.xml_too_large"})
MEMBER_NOT_ASKED = "member_not_asked"
MEMBER_UNREADABLE = "member_unreadable"
ETAG_INVALID = "etag_invalid"
PAGE_UNREADABLE = "page_unreadable"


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


async def _read(body: bytes) -> Multistatus:
    try:
        return await read_multistatus(body)
    except XmlRefused as refused:
        raise Unavailable(refused.code) from None


async def _report(client: DavClient, collection: str, base: str | None) -> Multistatus:
    try:
        answer = await client.request("REPORT", collection, body=sync_collection(base), depth="0")
        if answer.status in (403, 409):
            found = await read_error(answer.body)
            if found is not None and found.find(DAV, "valid-sync-token") is not None and base:
                raise TokenExpired()
            if found is not None and found.find(DAV, "supported-report") is not None:
                raise Unavailable(NO_SYNC_COLLECTION)
        return await _read(check(answer, 207).body)
    except Unavailable as failed:
        if failed.code in TOO_LARGE:
            raise TooLarge() from None
        raise


def _members(
    collection: str, found: Multistatus, counts: Counter[str]
) -> tuple[dict[str, bool], bool]:
    """The listed members by remote id (True: gone) and whether the listing was cut."""
    members: dict[str, bool] = {}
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
        members[hrefs.remote_id(segment)] = response.status in GONE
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
    wanted = [r for r in chunk if not members[r]]
    gone, bodies = await _fetched(client, collection, wanted, counts)
    reads = await _parsed(bodies, link.time_zone, counts)
    mine: set[str] | None = None
    if any(read.draft.organiser for read in reads.values()):
        mine = await addresses()
    items: list[RemoteItem] = []
    for remote in chunk:
        if members[remote] or remote in gone:
            items.append(RemoteItem(remote, None, deleted=True))
        elif (read := reads.get(remote)) is None:
            items.append(RemoteItem(remote, None))  # unread there: never applied
        else:
            self_ = read.organiser_is_self if mine is None else resources.mine(read.draft, mine)
            items.append(_item(remote, bodies[remote], read, self_))
    if len(ordered) > PAGE_SIZE:
        return Changes(items, next_page=Page(state.base, token, chunk[-1]).dump(), counts=counts)
    if truncated:
        return Changes(items, next_page=Page(token).dump(), counts=counts)
    return Changes(items, next_token=token, counts=counts)


async def _fetched(
    client: DavClient, collection: str, wanted: list[str], counts: Counter[str]
) -> tuple[set[str], dict[str, tuple[str, bytes]]]:
    """The members of `wanted` the multiget says are gone, and the ETag and data of
    those it delivered whole (see the module's rules)."""
    gone: set[str] = set()
    bodies: dict[str, tuple[str, bytes]] = {}
    if not wanted:
        return gone, bodies
    path = urlsplit(collection).path
    named = [path + hrefs.file_name(r) for r in wanted]
    try:
        answer = await client.request("REPORT", collection, body=multiget(named), depth="1")
        found = await _read(check(answer, 207).body)
    except Unavailable as failed:
        if failed.code not in TOO_LARGE:
            raise
        counts[MEMBER_UNREADABLE] += len(wanted)
        return gone, bodies
    asked = set(wanted)
    for response in found.responses:
        try:
            remote = hrefs.remote_id(hrefs.member(collection, response.href))
        except hrefs.NotAMember as passed:
            counts[passed.reason] += 1
            continue
        if remote not in asked or remote in gone or remote in bodies:
            counts[MEMBER_NOT_ASKED] += 1
            continue
        if response.status in GONE:
            gone.add(remote)
            continue
        raw = response.text(DAV, "getetag")
        data = response.text(CALDAV, "calendar-data")
        refused = response.status is not None and not 200 <= response.status < 300
        if refused or not raw or not data:
            continue  # counted below, with the members left out
        etag = etag_value(raw)
        if etag is None:
            counts[ETAG_INVALID] += 1
            asked.discard(remote)
            continue
        bodies[remote] = (etag, data.encode())
    if left := len(asked - gone - set(bodies)):
        counts[MEMBER_UNREADABLE] += left
    return gone, bodies


def _item(remote: str, body: tuple[str, bytes], read: resources.Read, self_: bool) -> RemoteItem:
    """A member read: its text kept when it is small enough and UTF-8 (review M10b-B-2;
    else read lossily: it takes only `busy` here), its copy mark (M10b-B-1)."""
    etag, data = body
    text: str | None = None
    if len(data) <= merge.MAX_BASE_BYTES:
        try:
            text = data.decode()
        except UnicodeDecodeError:
            text = None
    lossy = read.lossy or text is None
    mark = merge.copy_mark(data)
    return RemoteItem(
        remote, etag, read.draft, organiser_is_self=self_, lossy=lossy, text=text, copy_mark=mark
    )


async def _parsed(
    bodies: dict[str, tuple[str, bytes]], zone: str, counts: Counter[str]
) -> dict[str, resources.Read]:
    if not bodies:
        return {}
    remotes = list(bodies)
    try:
        parsed = await ical_bounded.parse_many_bounded(
            [bodies[r][1] for r in remotes],
            default_zone=zone,
            limit=1,
            cpu_seconds=get_settings().calendar_parse_cpu_seconds,
        )
    except ValidationFailed:  # the child gave up (CPU time, memory, its answer)
        counts[PAGE_UNREADABLE] += len(remotes)
        return {}
    found: dict[str, resources.Read] = {}
    for remote, one in zip(remotes, parsed, strict=True):
        read = resources.from_parsed(one, frozenset())
        if read is not None:
            found[remote] = read
    return found
