"""A person's linked calendars (plan M10 decisions 12 and 13, task 13c): the remote
calendars of one of her accounts, linking one, its mode, letting it go. Her own alone,
as accounts (`accounts.py`): another's link answers 404 `calendar_sync.link_not_found`.

- The provider is asked (`calendars`) with her access only after the caller's
  transaction ended (`between`, the router's commit: no transaction or pooled
  connection is held while it answers), within `context.PROVIDER_CALL_SECONDS`; a
  failure answers 502 with its code (`calendar_sync.*`, never text of the answer), a
  provider this installation does not serve 409 `calendar_sync.provider_unavailable`.
  The remote calendars come sorted by their id, paged by it. Every request that asks
  (the remote calendars, `link`, a mode change to `two_way`) counts against
  `REMOTE_LIMIT` (30) per person in 10 minutes (`RateLimiter`, key
  `long:calendar-remote:<principal>`, wall time; 429 `calendar_sync.remote_limited`
  with `Retry-After`, review R13c-4); a refusal asks nothing and counts nothing.
- `link` (`calendar.sync`): a new `external` calendar of her personal space (through
  `CalendarService.create`: it counts toward the space's 20), named and zoned as the
  provider says, and its link, due at once; a remote calendar the provider lets be
  read only is linked `read_only` when `two_way` is asked; one linked already 409
  `calendar_sync.already_linked`, an unknown one 404 `calendar_sync.remote_not_found`.
- `set_mode` (`calendar.sync`) at the link's `version` (409
  `calendar_sync.link_version_conflict`); `two_way` only where the provider lets it be
  written (409 `calendar_sync.remote_read_only`); to or from `busy_only` the calendar is
  read anew (`releasing.read_anew`).
- `unlink`: `releasing.release`, the events kept as a local calendar or removed.

Every change raises the account's `version` too and lets its lease go
(`changing.changed`, review R13c-1), so a round begun before (which read the links at
its start) writes nothing more and the next claim takes the account at once. Locks:
the account, then the link (`own_link`), then what `releasing.py` takes (R13c-2).
Audited `calendar.linked`, `calendar.link_changed`, `calendar.unlinked`, ids and the
mode only.
"""

import asyncio
import base64
import builtins
import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.clock import SYSTEM_CLOCK, Clock, WallClock
from app.core.errors import AppError, Conflict, NotFound, RateLimited, ValidationFailed
from app.core.pagination import PageParams, decode_id_cursor
from app.core.ratelimit import LONG, RateLimiter
from app.modules.audit.recorder import record
from app.modules.calendars import zones
from app.modules.calendars.models import DEFAULT_TIME_ZONE, NAME_MAX, CalendarKind
from app.modules.calendars.service import CalendarService, NewCalendar
from app.modules.calendars.sync.account_repository import AccountRepository, ListedLink
from app.modules.calendars.sync.accounts import AccountService, person_only
from app.modules.calendars.sync.changing import changed
from app.modules.calendars.sync.context import PROVIDER_CALL_SECONDS, TIMEOUT
from app.modules.calendars.sync.models import CalendarLink, LinkMode
from app.modules.calendars.sync.provider import (
    Access,
    NotAuthorized,
    RemoteCalendar,
    SyncError,
    SyncProvider,
)
from app.modules.calendars.sync.providers import PROVIDERS
from app.modules.calendars.sync.releasing import read_anew, release
from app.modules.connectors.credentials import CredentialUnavailable, credential_headers
from app.modules.connectors.models import Purpose
from app.modules.connectors.repository import personal_of

TARGET = "calendar_link"
REMOTE_LIMIT = 30
REMOTE_WINDOW = timedelta(minutes=10)
REMOTE_LIMITED = "calendar_sync.remote_limited"
LIMIT_CLOCK: Clock = WallClock()  # rate limits go by the wall time


class ProviderFailed(AppError):
    """The provider refused or failed (its code, never its words)."""

    status_code = 502
    code = "calendar_sync.unavailable"


def link_not_found() -> NotFound:
    return NotFound(code="calendar_sync.link_not_found")


@dataclass(frozen=True, slots=True)
class Remote:
    calendar: RemoteCalendar
    link_id: uuid.UUID | None


def _cursor(remote_id: str) -> str:
    return base64.urlsafe_b64encode(remote_id.encode()).decode()


def _after(cursor: str) -> str:
    try:
        return base64.urlsafe_b64decode(cursor.encode()).decode()
    except ValueError:
        raise ValidationFailed(code="pagination.invalid_cursor") from None


class LinkService:
    def __init__(
        self,
        session: AsyncSession,
        *,
        between: Callable[[], Awaitable[None]],
        providers: Mapping[str, SyncProvider] = PROVIDERS,
        clock: Clock = SYSTEM_CLOCK,
    ) -> None:
        self.session = session
        self.between = between
        self.providers = providers
        self.clock = clock

    def _repo(self, actor: Actor) -> AccountRepository:
        return AccountRepository(self.session, actor.org_id)

    async def _count(self, actor: Actor) -> None:
        """One request that asks the provider, within `REMOTE_LIMIT` (review R13c-4)."""
        limiter = RateLimiter(self.session, limit=REMOTE_LIMIT, window=REMOTE_WINDOW)
        key = f"{LONG}calendar-remote:{actor.principal}"
        now = LIMIT_CLOCK.now()
        if await limiter.admit(key, now) is not None:
            return
        refused = RateLimited(code=REMOTE_LIMITED)
        refused.retry_after = await limiter.retry_after(key, now)
        raise refused

    async def _asked(self, actor: Actor, account_id: uuid.UUID) -> builtins.list[RemoteCalendar]:
        account = await AccountService(self.session).own(actor, account_id)
        await require(self.session, actor, Action.CALENDAR_SYNC)
        provider = self.providers.get(account.provider)
        if provider is None:
            raise Conflict(code="calendar_sync.provider_unavailable")
        connectors = personal_of(self.session, actor.org_id, actor.principal.id, Purpose.CALENDAR)
        connector = await connectors.get(account.connector_id)
        assert connector is not None  # the account's foreign key
        origins = tuple(account.origins)
        await self._count(actor)
        await self.between()  # nothing held while the provider answers (commits the hit)
        try:
            headers = await credential_headers(connector, Purpose.CALENDAR)
            async with asyncio.timeout(PROVIDER_CALL_SECONDS):
                found = await provider.calendars(Access(headers, origins))
        except CredentialUnavailable:
            raise ProviderFailed(code=NotAuthorized.code) from None
        except TimeoutError:
            raise ProviderFailed(code=TIMEOUT) from None
        except SyncError as failed:
            raise ProviderFailed(code=failed.code) from None
        return sorted(found, key=lambda c: c.remote_id)

    async def remote_calendars(
        self, actor: Actor, account_id: uuid.UUID, params: PageParams
    ) -> pagination.Page[Remote]:
        found = await self._asked(actor, account_id)
        after = _after(params.cursor) if params.cursor else None
        rest = [c for c in found if after is None or c.remote_id > after]
        page = rest[: params.limit]
        linked = await self._repo(actor).linked(account_id)
        more = len(rest) > params.limit
        return pagination.Page[Remote](
            items=[Remote(c, linked.get(c.remote_id)) for c in page],
            next_cursor=_cursor(page[-1].remote_id) if more else None,
        )

    async def link(
        self, actor: Actor, account_id: uuid.UUID, remote_id: str, mode: LinkMode
    ) -> CalendarLink:
        remote = next(
            (c for c in await self._asked(actor, account_id) if c.remote_id == remote_id), None
        )
        if remote is None:
            raise NotFound(code="calendar_sync.remote_not_found")
        account = await AccountService(self.session).own(actor, account_id, lock=True)
        repo = self._repo(actor)
        if remote_id in await repo.linked(account.id):
            raise Conflict(code="calendar_sync.already_linked")
        space_id = await repo.personal_space(actor.principal.id)
        if space_id is None:
            raise NotFound(code="space.not_found")
        if mode == LinkMode.TWO_WAY and not remote.writable:
            mode = LinkMode.READ_ONLY  # the provider lets it be read only
        zone = remote.time_zone if remote.time_zone in zones.names() else None
        new = NewCalendar(
            name=(remote.name.strip() or remote.remote_id)[:NAME_MAX],
            time_zone=zone or DEFAULT_TIME_ZONE,
            kind=CalendarKind.EXTERNAL,
        )
        calendar = await CalendarService(self.session).create(actor, space_id, new)
        link = CalendarLink(
            org_id=actor.org_id,
            account_id=account.id,
            calendar_id=calendar.id,
            space_id=space_id,
            remote_id=remote_id,
            mode=mode,
            version=1,
        )
        await repo.add(link)
        changed(account, self.clock.now())
        details = {"account_id": str(account.id), "calendar_id": str(calendar.id), "mode": mode}
        await record(self.session, actor, "calendar.linked", TARGET, link.id, details)
        return link

    async def links(
        self, actor: Actor, account_id: uuid.UUID, params: PageParams
    ) -> pagination.Page[ListedLink]:
        account = await AccountService(self.session).own(actor, account_id)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self._repo(actor).link_page(account.id, after, params.limit + 1)
        return pagination.id_page(rows, params.limit, lambda listed: listed.link.id)

    async def get(self, actor: Actor, link_id: uuid.UUID) -> ListedLink:
        person_only(actor)
        found = await self._repo(actor).own_link(link_id, actor.principal.id)
        if found is None:
            raise link_not_found()
        [listed] = await self._repo(actor).link_page(found[1].id, None, 1, only=link_id)
        return listed

    async def set_mode(
        self, actor: Actor, link_id: uuid.UUID, mode: LinkMode, version: int
    ) -> CalendarLink:
        person_only(actor)
        found = await self._repo(actor).own_link(link_id, actor.principal.id)
        if found is None:
            raise link_not_found()
        await require(self.session, actor, Action.CALENDAR_SYNC)
        if mode == LinkMode.TWO_WAY and found[0].mode != mode:
            asked = await self._asked(actor, found[1].id)
            remote = next((c for c in asked if c.remote_id == found[0].remote_id), None)
            if remote is None:
                raise NotFound(code="calendar_sync.remote_not_found")
            if not remote.writable:
                raise Conflict(code="calendar_sync.remote_read_only")
        locked = await self._repo(actor).own_link(link_id, actor.principal.id, lock=True)
        if locked is None:
            raise link_not_found()
        link, account = locked
        if link.version != version:
            raise Conflict(
                code="calendar_sync.link_version_conflict",
                details={"current_version": link.version},
            )
        if link.mode == mode:
            return link
        if LinkMode.BUSY_ONLY in (link.mode, mode):
            await read_anew(self.session, actor, link)
        link.mode = mode
        link.version += 1
        changed(account, self.clock.now())
        await self.session.flush()
        await record(self.session, actor, "calendar.link_changed", TARGET, link.id, {"mode": mode})
        return link

    async def unlink(self, actor: Actor, link_id: uuid.UUID, *, keep_events: bool) -> None:
        person_only(actor)
        locked = await self._repo(actor).own_link(link_id, actor.principal.id, lock=True)
        if locked is None:
            raise link_not_found()
        link, account = locked
        changed(account, self.clock.now())
        await release(self.session, actor, link, keep_events=keep_events)
