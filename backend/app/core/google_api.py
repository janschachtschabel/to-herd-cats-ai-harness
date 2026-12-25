"""Calls to Google's REST APIs with an access (plan M11 task 2): what Drive
(`modules/drive/client.py`) asks Google, on the transport `core/google_transport.py`.

- `call`: one request with a `GoogleAccess`, only to an origin of the access
  (`google.origin_refused`, nothing sent), within `seconds` in all (`google.timeout`,
  a slow answer included). 401: renewed once (`GoogleAccess.renew`) and sent again;
  refused again `NotAuthorized`. Google asking to wait is `Throttled` (429 and 403
  `rateLimitExceeded`/`userRateLimitExceeded`, never "no access"); 403
  `insufficientPermissions`/`authError` is `NotAuthorized` (a grant without the
  scope); a 403 for the whole account or project (`ACCOUNT_WIDE`: the API not
  enabled, a domain's policy, …) is `Unavailable` `google.account_refused`, never
  "no such file" (R2-6). An answer that is no success is read under `ERROR_BYTES`
  whatever the caller's cap (R2-2), so it is judged by its status and reason. A
  status the caller names (`allow`) comes back; any other is `Unavailable`
  `google.http_<status>`; a redirect is never followed. A request may carry a JSON
  body (`content`, M11 Task 10: Gmail's `messages.send`); `judge=False` hands back the
  answer as it came after the one renewal, for a caller that tells its outcomes by
  status itself (a send: refused or unknown).
- `GoogleAccess` holds plain values and two functions, never an ORM row (`repr=False`
  for what reaches a token). `access_for(session, connector, purpose)` builds it in the
  caller's short transaction from the stored token; `headers()` renews a token about
  to expire and `renew()` one Google refused (`oauth/tokens.renew`, in its own unit,
  under the connector's row lock), both called with no transaction of the caller open
  (I5). A refused grant is `NotAuthorized`; a token the key cannot read
  `NotAuthorized` `google.credential_unreadable` (without any key `Unavailable`
  `google.secret_key_missing`); a provider that cannot renew just now `Unavailable`
  `google.credential_unavailable`.
"""

import asyncio
import json
import uuid
from collections.abc import Awaitable, Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.google_transport import (
    REFUSED,
    Answer,
    GoogleError,
    Into,
    NotAuthorized,
    Throttled,
    TooLarge,
    Unavailable,
    http_client,
    reason_of,
    send,
    waiting,
)
from app.core.models_base import utcnow

__all__ = [
    "GOOGLE_ORIGINS",
    "Answer",
    "GoogleAccess",
    "GoogleError",
    "NotAuthorized",
    "Throttled",
    "TooLarge",
    "Unavailable",
    "access_for",
    "call",
]

if TYPE_CHECKING:
    from app.modules.connectors.models import Connector, Purpose

GOOGLE_ORIGINS: tuple[str, ...] = ("https://www.googleapis.com",)
ERROR_BYTES = 64 * 1024  # an error answer is read under this cap, never the caller's
ACCOUNT_WIDE = frozenset(
    {
        "accessNotConfigured",
        "dailyLimitExceededUnreg",
        "domainPolicy",
        "accountDisabled",
        "projectDisabled",
        "keyInvalid",
        "ipRefererBlocked",
    }
)
ACCOUNT_REFUSED = "google.account_refused"


@dataclass(frozen=True, slots=True)
class GoogleAccess:
    connector_id: uuid.UUID
    purpose: str
    headers: Callable[[], Awaitable[dict[str, str]]] = field(repr=False)
    renew: Callable[[], Awaitable[None]] = field(repr=False)
    origins: tuple[str, ...] = GOOGLE_ORIGINS


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}".lower()


async def call(
    access: GoogleAccess,
    method: str,
    url: str,
    *,
    params: Mapping[str, str | Sequence[str]] | None = None,
    max_bytes: int,
    seconds: float = 20.0,
    allow: Collection[int] = (),
    content: bytes | None = None,
    judge: bool = True,
    into: Into | None = None,
    headers: Mapping[str, str] | None = None,
) -> Answer:
    """One request with `access`; see the module's docstring. `into` takes a success's
    bytes as they come (`google_transport.send`); `headers` are sent besides ours (a
    range, a content type other than JSON), never instead of the authorization."""
    if origin_of(url) not in {origin_of(o) for o in access.origins}:
        raise Unavailable("google.origin_refused")
    request = _Request(method, url, params, content, max_bytes, seconds, into, headers or {})
    try:
        async with asyncio.timeout(seconds), http_client(seconds) as http:
            answer = await _once(http, access, request)
            if answer.status == 401:
                await access.renew()
                answer = await _once(http, access, request)
    except TimeoutError:
        raise Unavailable("google.timeout") from None
    return judged(answer, allow) if judge else answer


@dataclass(frozen=True, slots=True)
class _Request:
    method: str
    url: str
    params: Mapping[str, str | Sequence[str]] | None
    content: bytes | None = field(repr=False)
    max_bytes: int
    seconds: float
    into: Into | None
    headers: Mapping[str, str]


async def _once(http: httpx.AsyncClient, access: GoogleAccess, request: _Request) -> Answer:
    headers = {"Accept": "application/json", **request.headers}
    if request.content is not None:
        headers.setdefault("Content-Type", "application/json")
    headers |= await access.headers()
    return await send(
        http,
        request.method,
        request.url,
        params=request.params,
        headers=headers,
        content=request.content,
        request_seconds=request.seconds,
        max_bytes=request.max_bytes,
        error_bytes=ERROR_BYTES,
        into=request.into,
    )


def judged(answer: Answer, allow: Collection[int] = ()) -> Answer:
    status = answer.status
    if 200 <= status < 300:
        return answer
    if status == 401:
        raise NotAuthorized()
    reason = reason_of(json_of(answer.body)) if status in (403, 429) else None
    if status == 403 and reason in REFUSED:
        raise NotAuthorized()
    wait = waiting(status, reason, answer.retry_after)
    if wait is not None:
        raise Throttled(wait)
    if status == 403 and reason in ACCOUNT_WIDE:
        raise Unavailable(ACCOUNT_REFUSED)
    if status in allow:
        return answer
    raise Unavailable(f"google.http_{status}")


def json_of(body: bytes) -> object:
    """The body as JSON, or None for anything else (nested too deep included)."""
    try:
        return json.loads(body) if body.strip() else None
    except (ValueError, RecursionError):
        return None


async def access_for(
    session: AsyncSession, connector: "Connector", purpose: "Purpose"
) -> GoogleAccess:
    """The access of an OAuth `connector` of `purpose`, from its stored token as the
    session reads it now (no network: a token about to expire is renewed by
    `headers()`, later, with no transaction open)."""
    from app.modules.connectors import credentials  # noqa: PLC0415 (modules use core)
    from app.modules.connectors.models import AuthKind  # noqa: PLC0415
    from app.modules.oauth import tokens  # noqa: PLC0415

    await session.refresh(connector, ["secret_ref", "refresh_token_ref", "token_expires_at"])
    try:
        credentials.check_purpose(connector, purpose)
        if connector.auth_kind != AuthKind.OAUTH:
            raise credentials.WrongKind()
        held = {"token": tokens.plain_token(connector)}
    except credentials.CredentialUnavailable as failure:
        raise _credential_error(failure) from None
    org_id, connector_id = connector.org_id, connector.id
    renewable = connector.refresh_token_ref is not None
    expires = connector.token_expires_at

    async def renewed(used: str | None) -> None:
        try:
            fresh = await tokens.renew(org_id, connector_id, used=used, purpose=purpose)
        except credentials.CredentialUnavailable as failure:
            raise _credential_error(failure) from None
        held["token"] = fresh.get("Authorization", "").removeprefix("Bearer ")

    async def headers() -> dict[str, str]:
        nonlocal expires
        if renewable and expires is not None and tokens.expiring(expires, utcnow()):
            expires = None  # renewed once here; Google's 401 renews again if it must
            await renewed(None)
        return {"Authorization": f"Bearer {held['token']}"}

    async def renew() -> None:
        await renewed(held["token"])

    return GoogleAccess(connector_id, purpose.value, headers, renew)


def _credential_error(failure: Exception) -> GoogleError:
    from app.modules.connectors import credentials  # noqa: PLC0415

    if isinstance(failure, credentials.NotAuthorized | credentials.WrongKind):
        return NotAuthorized()
    if isinstance(failure, credentials.WrongPurpose):
        return NotAuthorized("google.wrong_purpose")
    if isinstance(failure, credentials.CredentialUnreadable):
        secret = get_settings().secret_key
        if secret is None or not secret.get_secret_value():
            return Unavailable("google.secret_key_missing")
        return NotAuthorized("google.credential_unreadable")
    return Unavailable("google.credential_unavailable")
