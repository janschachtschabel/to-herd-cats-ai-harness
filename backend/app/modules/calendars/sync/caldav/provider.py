"""The CalDAV provider (plan M10 task 15, decisions 13, 18 and 19; RFC 4791, 6578,
6764): `SyncProvider` and `Verifies` over `client`, `discovery`, `changes`, `writes`.

- The access: the connector's header `Authorization` holds `base64(user:password)`
  (RFC 7617; stored without the scheme, task 13c, as `core/secrets` refuses a space);
  it is sent as `Basic <secret>`, only to the confirmed origins (`Access.origins`,
  `client.DavClient`). A missing or malformed one is `NotAuthorized` before anything is
  sent.
- `calendars`: the access's calendars of events that offer `sync-collection`
  (`discovery.find_calendars`; a home on an origin she did not confirm is not asked).
- `verify` (connecting): `OtherHosts` when the calendars lie on origins she has not
  confirmed (the person confirms them too, I14), `calendar_sync.
  caldav_no_sync_collection` when the server offers no `sync-collection` (decision 13).
- `changes`, `put`, `delete`: `changes.read`, `writes.put`, `writes.delete`; a calendar
  (`LinkState.remote_id`, its absolute address) off the confirmed origins is never
  asked (`calendar_sync.href_outside`). The provider never raises `RemoteIdGone`
  (CalDAV takes a deleted name again).
- DTSTAMP is the provider's clock's now.
"""

from collections.abc import Callable

from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.config import Settings, get_settings
from app.modules.calendars.sync.caldav import changes, discovery, writes
from app.modules.calendars.sync.caldav.changes import NO_SYNC_COLLECTION
from app.modules.calendars.sync.caldav.client import DavClient
from app.modules.calendars.sync.provider import (
    Access,
    Changes,
    LinkState,
    NotAuthorized,
    OtherHosts,
    OutItem,
    RemoteCalendar,
    Stored,
    Unavailable,
)

_TOKEN68 = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~+/=")


def basic(access: Access) -> str:
    """The `Authorization` value for the access (never logged, never in an error)."""
    secret = access.headers.get("Authorization", "")
    if not secret or not set(secret) <= _TOKEN68 or not access.origins:
        raise NotAuthorized()
    return f"Basic {secret}"


class CalDavProvider:
    def __init__(
        self, settings: Callable[[], Settings] = get_settings, clock: Clock = SYSTEM_CLOCK
    ) -> None:
        self.settings = settings
        self.clock = clock

    def __repr__(self) -> str:
        return "CalDavProvider()"

    def _client(self, access: Access) -> DavClient:
        return DavClient(frozenset(access.origins), basic(access), self.settings())

    def _headers(self, access: Access) -> dict[str, str]:
        return {"Authorization": basic(access)}

    async def _found(self, access: Access) -> discovery.Discovered:
        return await discovery.find_calendars(
            access.origins[0] if access.origins else "",
            self._headers(access),
            confirmed=frozenset(access.origins),
            settings=self.settings(),
        )

    async def calendars(self, access: Access) -> list[RemoteCalendar]:
        return (await self._found(access)).calendars

    async def verify(self, access: Access) -> None:
        found = await self._found(access)
        if found.other_hosts:
            raise OtherHosts(sorted(found.other_hosts))
        if not found.sync_collection:
            raise Unavailable(NO_SYNC_COLLECTION)

    async def changes(self, access: Access, link: LinkState, page: str | None) -> Changes:
        async def addresses() -> set[str]:
            return await discovery.addresses_of(
                access.origins[0], self._headers(access), confirmed=frozenset(access.origins)
            )

        return await changes.read(self._client(access), link, page, addresses)

    async def put(
        self, access: Access, link: LinkState, item: OutItem, *, etag: str | None
    ) -> Stored:
        return await writes.put(self._client(access), link, item, etag=etag, now=self.clock.now())

    async def delete(
        self, access: Access, link: LinkState, remote_id: str, *, etag: str | None
    ) -> None:
        await writes.delete(self._client(access), link, remote_id, etag=etag)
