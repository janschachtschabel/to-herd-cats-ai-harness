"""A person's linked calendars (plan M10 decisions 12 and 13, task 13c): the remote
calendars of one of her accounts, linking one, its mode, letting it go. Her own alone,
as accounts (`accounts.py`): another's link answers 404 `calendar_sync.link_not_found`.

- The provider is asked (`calendars`) with her access only after the caller's
  transaction ended (`between`, the router's commit: no transaction or pooled
  connection is held while it answers), within `context.PROVIDER_CALL_SECONDS`; a
  failure answers 502 with its code (`calendar_sync.*`, never text of the answer), a
  provider this installation does not serve 409 `calendar_sync.provider_unavailable`.
  The remote calendars come sorted by their id, paged by it: the cursor is that id as
  one part (`pagination.encode_parts_cursor`), read strictly before anything is asked
  or counted (printable, at most `REMOTE_ID_MAX`; else the shared 422
  `validation_failed`, which spends none of her asks). Every request that asks
  (the remote calendars, `link`, a mode change to `two_way`) counts against
  `remote_limit.REMOTE_LIMIT` (30) per person in 10 minutes (429
  `calendar_sync.remote_limited` with `Retry-After`, review R13c-4), as CalDAV
  discovery and connecting do (R15-8); a refusal asks nothing and counts nothing. A
  provider that names its account is asked for it too: another account than the one
  the account's rounds kept answers 502 `calendar_sync.identity_changed`
  (`identity.differs`, task 14; nothing is written). The access is judged and
  renewed as a round does (`access.access_of`, review R14-15).
- `link` (`calendar.sync`): a new `external` calendar of her personal space (through
  `CalendarService.create`: it counts toward the space's 20), named and zoned as the
  provider says, and its link, due at once; a remote calendar the provider lets be
  read only is linked `read_only` when `two_way` is asked; one linked already 409
  `calendar_sync.already_linked`, an unknown one 404 `calendar_sync.remote_not_found`.
- `set_mode` (`calendar.sync`) at the link's `version` (409
  `calendar_sync.link_version_conflict`); `two_way` only where the provider lets it be
  written (409 `calendar_sync.remote_read_only`); to or from `busy_only`, and away from
  `two_way` (review M10b-A-2: what was not yet sent would stay unsent for good), the
  calendar is read anew (`releasing.read_anew`). The account's copy target keeps `two_way` (409
  `calendar_sync.copy_target_mode`, review R16-5: its copies are written there; another
  target is chosen first, which withdraws them while the link still writes).
- `unlink`: `releasing.release`, the events kept as a local calendar or removed.

Every change raises the account's `version` too and lets its lease go
(`changing.changed`, review R13c-1), so a round begun before (which read the links at
its start) writes nothing more and the next claim takes the account at once. Locks:
the account, then the link (`own_link`), then what `releasing.py` takes (R13c-2).
Audited `calendar.linked`, `calendar.link_changed`, `calendar.unlinked`, ids and the
mode only.
"""

import builtins
import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import get_settings
from app.core.errors import Conflict, NotFound
from app.core.pagination import (
    PageParams,
    decode_id_cursor,
    decode_parts_cursor,
    encode_parts_cursor,
    invalid_cursor,
)
from app.modules.audit.recorder import record
from app.modules.calendars import zones
from app.modules.calendars.live import CHANGED, announce
from app.modules.calendars.models import DEFAULT_TIME_ZONE, NAME_MAX, CalendarKind
from app.modules.calendars.service import CalendarService, NewCalendar
from app.modules.calendars.sync import identity, remote_limit
from app.modules.calendars.sync.access import access_of
from app.modules.calendars.sync.account_repository import AccountRepository, ListedLink
from app.modules.calendars.sync.accounts import AccountService, person_only
from app.modules.calendars.sync.changing import changed
from app.modules.calendars.sync.context import PROVIDER_CALL_SECONDS, asking
from app.modules.calendars.sync.errors import ProviderFailed
from app.modules.calendars.sync.models import REMOTE_ID_MAX, CalendarLink, LinkMode
from app.modules.calendars.sync.provider import (
    KnowsIdentity,
    RemoteCalendar,
    SyncError,
    SyncProvider,
)
from app.modules.calendars.sync.providers import PROVIDERS
from app.modules.calendars.sync.releasing import read_anew, release
from app.modules.connectors.models import Purpose
from app.modules.connectors.repository import personal_of

TARGET = "calendar_link"
COPY_TARGET_MODE = "calendar_sync.copy_target_mode"


def link_not_found() -> NotFound:
    return NotFound(code="calendar_sync.link_not_found")


@dataclass(frozen=True, slots=True)
class Remote:
    calendar: RemoteCalendar
    link_id: uuid.UUID | None


def _cursor(remote_id: str) -> str:
    return encode_parts_cursor(remote_id)


def _after(cursor: str) -> str:
    """The remote id a page goes on after: one printable text of at most
    `REMOTE_ID_MAX` characters, else the shared 422 `validation_failed`."""
    (remote_id,) = decode_parts_cursor(cursor, 1)
    if not remote_id or len(remote_id) > REMOTE_ID_MAX or not remote_id.isprintable():
        raise invalid_cursor()
    return remote_id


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
        await remote_limit.count(self.session, actor)

    async def _asked(self, actor: Actor, account_id: uuid.UUID) -> builtins.list[RemoteCalendar]:
        account = await AccountService(self.session).own(actor, account_id)
        await require(self.session, actor, Action.CALENDAR_SYNC)
        provider = self.providers.get(account.provider)
        if provider is None:
            raise Conflict(code="calendar_sync.provider_unavailable")
        connectors = personal_of(self.session, actor.org_id, actor.principal.id, Purpose.CALENDAR)
        connector = await connectors.get(account.connector_id)
        assert connector is not None  # the account's foreign key
        kept, kept_key = account.identity_digest, account.identity_key
        await self._count(actor)
        await self.between()  # nothing held while the provider answers (commits the hit)
        try:
            access = await access_of(account, connector)  # as a round judges it (R14-15)
            async with asking(PROVIDER_CALL_SECONDS):
                found = await provider.calendars(access)
                if isinstance(provider, KnowsIdentity):  # another account's: refused
                    subject = await provider.identity(access)
                    settings = get_settings()
                    if identity.differs(kept, kept_key, account.provider, subject, settings):
                        raise ProviderFailed(code=identity.IDENTITY_CHANGED)
        except SyncError as failed:
            raise ProviderFailed(code=failed.code) from None
        return sorted(found, key=lambda c: c.remote_id)

    async def remote_calendars(
        self, actor: Actor, account_id: uuid.UUID, params: PageParams
    ) -> pagination.Page[Remote]:
        after = _after(params.cursor) if params.cursor else None  # before any ask
        found = await self._asked(actor, account_id)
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
        if account.copy_link_id == link.id:  # copies are written there (review R16-5)
            raise Conflict("Choose another copy target first", code=COPY_TARGET_MODE)
        if LinkMode.BUSY_ONLY in (link.mode, mode) or link.mode == LinkMode.TWO_WAY:
            await read_anew(self.session, actor, link)  # nothing unsent stays (M10b-A-2)
        link.mode = mode
        link.version += 1
        changed(account, self.clock.now())
        await self.session.flush()
        await record(self.session, actor, "calendar.link_changed", TARGET, link.id, {"mode": mode})
        await announce(self.session, actor, CHANGED, link.space_id, link.calendar_id)  # M10c-C-4
        return link

    async def unlink(self, actor: Actor, link_id: uuid.UUID, *, keep_events: bool) -> None:
        person_only(actor)
        locked = await self._repo(actor).own_link(link_id, actor.principal.id, lock=True)
        if locked is None:
            raise link_not_found()
        link, account = locked
        changed(account, self.clock.now())
        await release(self.session, actor, link, keep_events=keep_events)
