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
- `RemoteItem.organiser_is_self`: the person of the account organises it (I12);
  `is_copy`: a copy this system wrote (task 16, I17), never an event here. An item
  with no draft that is not deleted is one the provider could not read (a resource
  holding no series): counted, never applied, and still met by a full read (task 15).
  `Changes.counts`: what the provider passed over, by kind (counted with the round's,
  e.g. CalDAV's `href_on_another_host`).
- `Verifies` (optional): a provider that checks an access before it is stored
  (`verify`, called by `AccountService.connect` with no transaction held): CalDAV's
  calendar home on another origin is `OtherHosts` (409, the person confirms them
  too), a server without `sync-collection` `calendar_sync.caldav_no_sync_collection`.
- Failures: `NotAuthorized` (the access was refused: `needs_reconnect`),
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
    (None: everything) and the calendar's zone (for floating times)."""

    remote_id: str
    sync_token: str | None
    time_zone: str


@dataclass(frozen=True, slots=True)
class RemoteItem:
    remote_id: str
    etag: str | None
    draft: EventDraft | None = None  # None once deleted
    deleted: bool = False
    organiser_is_self: bool = True
    is_copy: bool = False


@dataclass(frozen=True, slots=True)
class Changes:
    items: list[RemoteItem]
    next_page: str | None = None
    next_token: str | None = None  # on the last page
    counts: Mapping[str, int] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class OutItem:
    remote_id: str
    draft: EventDraft
    organiser_is_self: bool = True


@dataclass(frozen=True, slots=True)
class Stored:
    remote_id: str
    etag: str | None
    content_hash: bytes | None = None  # what the provider holds now, when it can tell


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
