"""What the sync engine asks of a calendar provider (plan M10 decision 13, task 13b):
Google (task 14) and CalDAV (task 15) each fulfil `SyncProvider`; the tests use a
provider in memory (`tests/support/fake_calendar_provider.py`).

- `Access`: the headers that carry the person's access (their values never in a
  repr, log or error) and the origins she confirmed (decision 18, I14: a provider
  sends them nowhere else); `renew`, for an OAuth access, renews its token once the
  provider refused it (task 14).
- `changes` reads one page of what changed since the link's token (`LinkState`); its
  last page names the next token. An expired token is `TokenExpired`: the engine then
  reads everything anew (`sync_token` None).
- `put` writes one event (a series with its overrides) under its remote id, made by
  the engine before the first send (`CalendarEventLink.remote_id_for`): `etag` None
  creates it, a second attempt of a create meets the same id and must not make a
  second object; with an ETag it is sent `If-Match` (`PreconditionFailed` when the
  remote object changed meanwhile). `RemoteIdGone`: the provider never takes that id
  again (Google keeps a deleted id); the engine raises the generation.
- `RemoteItem.text` (CalDAV): the resource as read, kept on a `two_way` event link
  (`OutItem.base_text`, `Stored.text` after a write) so a push merges into it and never
  takes away what the read left out (review M10b-B-2, `caldav/merge.py`);
  `copy_mark`: the object is a mirror copy made here, and whose (`remote_ids`, review
  M10b-B-1): another account's is never an event of a mirror.
- `RemoteItem.organiser_is_self`: the person of the account organises it (I12); `lossy`:
  the read left something out (attendees beyond 100, a text cut, an occurrence it
  could not take: review R14-3), so the event is read-only here but for `busy` and her
  answer, and the provider sends nothing else of it. An item with no draft that is not
  deleted is one the provider could not read (a resource holding no series): counted,
  never applied, and still met by a full read (tasks 14 and 15).
- `Changes.counts`: what the provider passed over, left or bounded on a page, by code
  (counted with the round's, e.g. CalDAV's `href_on_another_host`, Google's
  `calendar_sync.exceptions_cut`; R14-13).
- `LinkState.identity`: the account's own name as `KnowsIdentity` gave it this round
  (Google: her primary calendar's id, her address), for a provider that tells her own
  answer by it (review R14-4); None when the provider names none.
- `Stored.complete` False: the put went only part of the way (it stays within a fixed
  number of requests, review R14-1/R14-11); the engine keeps the link a partial push
  and sends again next round. `left`: codes of what the put could not write (an
  occurrence the provider does not have, R14-13): the link stays a partial push.
  `withdrawn`: the remote object was deleted because the event is cancelled here (a
  provider that shows no cancelled event, review R14-2).
- `Verifies` (optional): a provider that checks an access before it is stored
  (`verify`, called by `AccountService.connect` with no transaction held): CalDAV's
  calendar home on another origin is `OtherHosts` (409, the person confirms them
  too), a server without `sync-collection` `calendar_sync.caldav_no_sync_collection`.
- Failures: `Refused` (the provider refused one object, a 400/403/404 of one event:
  the engine gives up that event this round and goes on, review R14-10),
  `CalendarGone` (the remote calendar is gone: that link alone stops), `NotAuthorized`
  (the access was refused: `needs_reconnect`),
  `Throttled(retry_after)` (asked to wait), `Unavailable` (anything else, counted
  toward `failing`). Each carries a code, never text of an answer: a code that is
  not a short code of ours (`calendar_sync.<lower-case word>`, at most
  `models.CODE_MAX` characters) becomes `FAILED` whole, never cut into a new string
  (review R13b-7: `last_code` holds it).
"""

import re
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Protocol, runtime_checkable

from app.modules.calendars.ical.drafts import EventDraft
from app.modules.calendars.sync.models import CODE_MAX

FAILED = "calendar_sync.failed"
_SHORT_CODE = re.compile(r"calendar_sync\.[a-z0-9_]+")


def known_code(code: str) -> str:
    """`code` when it is a short code of ours, else `FAILED`."""
    if len(code) <= CODE_MAX and _SHORT_CODE.fullmatch(code):
        return code
    return FAILED


@dataclass(frozen=True, slots=True)
class Access:
    headers: Mapping[str, str] = field(repr=False)
    origins: tuple[str, ...] = ()
    # An OAuth access renewed after the provider refused its token (task 14): renews
    # `headers` in place (`sync/access.py`), or raises `NotAuthorized`/`Unavailable`.
    renew: Callable[[], Awaitable[None]] | None = field(default=None, repr=False, compare=False)


@dataclass(frozen=True, slots=True)
class RemoteCalendar:
    remote_id: str
    name: str
    writable: bool
    time_zone: str | None = None


@dataclass(frozen=True, slots=True)
class LinkState:
    """What a provider needs of a link: the remote calendar, the token to read from
    (None: everything), the calendar's zone (for floating times) and the account's
    identity this round (`KnowsIdentity`, None without)."""

    remote_id: str
    sync_token: str | None
    time_zone: str
    identity: str | None = field(default=None, repr=False)


@dataclass(frozen=True, slots=True)
class RemoteItem:
    remote_id: str
    etag: str | None
    draft: EventDraft | None = None  # None once deleted
    deleted: bool = False
    organiser_is_self: bool = True
    lossy: bool = False
    text: str | None = field(default=None, repr=False)  # CalDAV: the resource as read
    copy_mark: str | None = None  # a copy made here, by whose account (`remote_ids`)


@dataclass(frozen=True, slots=True)
class Changes:
    items: list[RemoteItem]
    next_page: str | None = None
    next_token: str | None = None  # on the last page
    counts: Mapping[str, int] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class OutItem:
    """One event as it is sent; `copy`: a mirror copy (task 16), never written over a
    remote object of another id (review R16-6: a CalDAV UID conflict is `Refused`)."""

    remote_id: str
    draft: EventDraft
    organiser_is_self: bool = True
    copy: bool = False
    owner: str | None = field(default=None, repr=False)  # a copy's `remote_ids.owner_mark`
    base_text: str | None = field(default=None, repr=False)  # `RemoteItem.text` as kept


@dataclass(frozen=True, slots=True)
class Stored:
    remote_id: str
    etag: str | None
    content_hash: bytes | None = None  # what the provider holds now, when it can tell
    complete: bool = True
    left: tuple[str, ...] = ()
    withdrawn: bool = False
    text: str | None = field(default=None, repr=False)  # CalDAV: the resource as written


class SyncError(Exception):
    code = "calendar_sync.error"

    def __init__(self, code: str | None = None) -> None:
        if code is not None:
            self.code = known_code(code)
        super().__init__(self.code)


class TokenExpired(SyncError):
    code = "calendar_sync.token_expired"


class PreconditionFailed(SyncError):
    code = "calendar_sync.precondition_failed"


class RemoteIdGone(SyncError):
    code = "calendar_sync.remote_id_gone"


class Refused(SyncError):
    """The provider refused one object (not the account): that event is given up."""

    code = "calendar_sync.refused"


class CalendarGone(SyncError):
    code = "calendar_sync.calendar_gone"


class NotAuthorized(SyncError):
    code = "calendar_sync.not_authorized"


class Unavailable(SyncError):
    code = "calendar_sync.unavailable"


class TooLarge(SyncError):
    """A remote calendar whose listing passes the byte cap (CalDAV, review R15-11): the
    engine turns the link `too_large`, as for too many events."""

    code = "calendar_sync.listing_too_large"


class OtherHosts(SyncError):
    """The access reaches its calendars on origins the person has not confirmed."""

    code = "calendar_sync.caldav_other_host"

    def __init__(self, hosts: list[str]) -> None:
        super().__init__()
        self.hosts = hosts


class Throttled(SyncError):
    code = "calendar_sync.throttled"

    def __init__(self, retry_after: timedelta) -> None:
        super().__init__()
        self.retry_after = retry_after


class SyncProvider(Protocol):
    async def calendars(self, access: Access) -> list[RemoteCalendar]: ...

    async def changes(self, access: Access, link: LinkState, page: str | None) -> Changes: ...

    async def put(
        self, access: Access, link: LinkState, item: OutItem, *, etag: str | None
    ) -> Stored: ...

    async def delete(
        self, access: Access, link: LinkState, remote_id: str, *, etag: str | None
    ) -> None: ...


@runtime_checkable
class Verifies(Protocol):
    async def verify(self, access: Access) -> None: ...


@runtime_checkable
class KnowsIdentity(Protocol):
    """A provider that names the account an access reaches (task 14, `identity.py`):
    a stable id of it (Google: its primary calendar's id), compared by a keyed digest
    only."""

    async def identity(self, access: Access) -> str: ...
