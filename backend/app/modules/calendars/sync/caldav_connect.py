"""Connecting a CalDAV account (plan M10 task 15, decisions 13 and 18, I14): what
`AccountService` checks before it stores an access.

- `discover(url)`: the origin the person is shown and confirms, found without any
  credentials (`caldav.discovery.find_origin`). An address or redirect she may not use
  is 422 with its code (`calendar_sync.origin_invalid`, `.origin_not_https`,
  `.origin_private`, `.redirect_blocked`, `.redirect_invalid`,
  `.too_many_redirects`); a server that cannot be reached 502 `ProviderFailed`, as is
  one that has not answered within the provider call limit (`calendar_sync.timeout`,
  review R15-3).
- `checked_origins`: the origins she confirmed, bare, each once: `https`, plain `http`
  only for a host the operator lists in `HERD_CALENDAR_ALLOWED_HOSTS`
  (`calendar_sync.origin_not_https`), a private address only when listed
  (`calendar_sync.origin_private`), anything else `connector.origin_invalid`.
- `basic_secret`: `base64(user:password)` (RFC 7617), what the connector stores (the
  provider sends it as `Basic <secret>`).
- `verify`: a provider that checks an access (`provider.Verifies`, CalDAV) is asked with
  it once the caller's transaction ended (`between`), within the provider call limit:
  calendars on origins she has not confirmed 409 `calendar_sync.caldav_other_host`
  with `details.hosts` (at most `MAX_HOSTS`, as many origins as an account may hold;
  she confirms them and connects again), a server without
  `sync-collection` 422 `calendar_sync.caldav_no_sync_collection` (decision 13), a
  refused password 422 `calendar_sync.not_authorized`, any other failure 502 with its
  code. Nothing is stored before it passed.
"""

import asyncio
import base64
from collections.abc import Awaitable, Callable

from pydantic import SecretStr

from app.core.config import get_settings
from app.core.errors import Conflict, ValidationFailed
from app.modules.calendars.sync.caldav import hrefs
from app.modules.calendars.sync.caldav.changes import NO_SYNC_COLLECTION
from app.modules.calendars.sync.caldav.discovery import DiscoveryFailed, Found, find_origin
from app.modules.calendars.sync.context import PROVIDER_CALL_SECONDS, TIMEOUT
from app.modules.calendars.sync.errors import ProviderFailed
from app.modules.calendars.sync.provider import (
    Access,
    NotAuthorized,
    OtherHosts,
    SyncError,
    SyncProvider,
    Verifies,
)
from app.modules.calendars.sync.schemas import MAX_ORIGINS
from app.modules.connectors import purposes

REFUSED_ADDRESSES = frozenset(
    {
        "calendar_sync.origin_invalid",
        "calendar_sync.origin_not_https",
        "calendar_sync.origin_private",
        "calendar_sync.redirect_blocked",
        "calendar_sync.redirect_invalid",
        "calendar_sync.too_many_redirects",
    }
)
KEPT = ("calendar_sync.origin_private", "calendar_sync.origin_not_https")
MAX_HOSTS = MAX_ORIGINS


async def discover(url: str) -> Found:
    try:
        async with asyncio.timeout(PROVIDER_CALL_SECONDS):
            return await find_origin(url)
    except TimeoutError:
        raise ProviderFailed(code=TIMEOUT) from None
    except DiscoveryFailed as failed:
        code = failed.code
        if code == "calendar_sync.blocked":
            code = "calendar_sync.origin_private"
        if code in REFUSED_ADDRESSES:
            raise ValidationFailed(code=code) from None
        raise ProviderFailed(code=code) from None


def checked_origins(origins: list[str]) -> list[str]:
    """Bare origins in their one spelling, each once (see the module's rules)."""
    found: list[str] = []
    for origin in origins:
        bare = purposes.bare_origin(origin, plain_http=True)
        try:
            hrefs.origin(bare, get_settings())
        except hrefs.OriginRefused as refused:
            code = refused.code if refused.code in KEPT else "connector.origin_invalid"
            raise ValidationFailed(code=code) from None
        if bare not in found:
            found.append(bare)
    return found


def basic_secret(username: str, password: SecretStr) -> SecretStr:
    """`user:password` in base64 (RFC 7617); a user name holds no `:` nor control."""
    if ":" in username or not username.isprintable():
        raise ValidationFailed(code="calendar_sync.username_invalid")
    joined = f"{username}:{password.get_secret_value()}".encode()
    return SecretStr(base64.b64encode(joined).decode())


async def verify(
    provider: SyncProvider | None,
    origins: list[str],
    secret: SecretStr,
    between: Callable[[], Awaitable[None]] | None,
) -> None:
    if not isinstance(provider, Verifies):
        return
    if between is not None:
        await between()  # nothing held while the server answers
    access = Access({"Authorization": secret.get_secret_value()}, tuple(origins))
    try:
        async with asyncio.timeout(PROVIDER_CALL_SECONDS):
            await provider.verify(access)
    except TimeoutError:
        raise ProviderFailed(code=TIMEOUT) from None
    except OtherHosts as elsewhere:
        hosts = sorted(elsewhere.hosts)[:MAX_HOSTS]
        raise Conflict(code=elsewhere.code, details={"hosts": hosts}) from None
    except NotAuthorized:
        raise ValidationFailed(code=NotAuthorized.code) from None
    except SyncError as failed:
        if failed.code == NO_SYNC_COLLECTION:
            raise ValidationFailed(code=failed.code) from None
        raise ProviderFailed(code=failed.code) from None
