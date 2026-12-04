"""Requests to the Google Calendar API v3 (plan M10 task 14): our own small client.

- Every request goes through `core/egress.py` (public addresses only, https only; the
  operator's proxy `HERD_AI_EGRESS_PROXY` when set), to the API's base alone, and only
  when its origin is one the person confirmed (`Access.origins`, decision 18, I14;
  else `ORIGIN_REFUSED`). `User-Agent: to-herd-cats-ai/<version>`, never the library's.
  At most `MAX_BYTES` of an answer are read (`TOO_LARGE`), JSON only (`INVALID`).
- 401: the access is renewed once (`Access.renew`, an OAuth token) and the request
  sent again; refused again, or nothing to renew: `NotAuthorized`.
- 403 with Google's reasons `rateLimitExceeded`/`userRateLimitExceeded` and 429:
  `Throttled` by `Retry-After` (else a minute; 1 s to 1 h); `quotaExceeded`/
  `dailyLimitExceeded`: an hour. 403 `insufficientPermissions`/`authError`:
  `NotAuthorized` (a grant without our scopes). 412: `PreconditionFailed`.
- A status the caller names (`allow`, e.g. 404, 409, 410) comes back as it is; 400,
  403 (any other reason), 404 and 409 refuse one object (`Refused`, review R14-10: the
  engine gives up that event, not the account); any other is `Unavailable` with
  `calendar_sync.http_<status>`; a failed connection `timeout`, `blocked`, `tls` or
  `unreachable`. Only codes, never the answer's text or the access's headers, reach an
  error or a log.
- One client serves one provider call: at most `MAX_REQUESTS` requests (review R14-1,
  R14-11; `left` says how many remain, a request beyond is `Unavailable` with
  `OVER_BUDGET`, which the callers never reach) within `CALL_SECONDS` (each request's
  timeout is cut to what remains; `time_left`), below the engine's limit of a call
  (`context.PROVIDER_CALL_SECONDS`).
"""

import json
import ssl
import time
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.core import egress
from app.core.egress import EgressBlocked, EgressRules
from app.core.telemetry import SERVICE_NAME
from app.modules.ai.provider import egress_proxy
from app.modules.calendars.sync.provider import (
    Access,
    NotAuthorized,
    PreconditionFailed,
    Refused,
    Throttled,
    Unavailable,
)
from app.version import app_version

type Json = dict[str, Any]

RULES = EgressRules(allow_private=False, allow_http=False)
TIMEOUT_SECONDS = 30.0
CALL_SECONDS = 50.0  # below `context.PROVIDER_CALL_SECONDS`
MAX_REQUESTS = 50
OVER_BUDGET = "calendar_sync.request_budget"
MAX_BYTES = 8 * 1024 * 1024
ORIGIN_REFUSED = "calendar_sync.origin_refused"
TOO_LARGE = "calendar_sync.too_large"
INVALID = "calendar_sync.invalid_answer"
WAIT = timedelta(minutes=1)
QUOTA_WAIT = timedelta(hours=1)
SHORTEST, LONGEST = timedelta(seconds=1), timedelta(hours=1)
_THROTTLED = {"rateLimitExceeded", "userRateLimitExceeded"}
_QUOTA = {"quotaExceeded", "dailyLimitExceeded"}
_REFUSED = {"insufficientPermissions", "authError"}
_ONE_OBJECT = {400, 403, 404, 409}


@dataclass(frozen=True, slots=True)
class Reply:
    status: int
    data: Json | None
    retry_after: str | None = None


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}".lower()


def _reason(data: Json | None) -> str | None:
    error = data.get("error") if isinstance(data, Mapping) else None
    errors = error.get("errors") if isinstance(error, Mapping) else None
    first = errors[0] if isinstance(errors, list) and errors else None
    reason = first.get("reason") if isinstance(first, Mapping) else None
    return reason if isinstance(reason, str) else None


def _wait(value: str | None, default: timedelta = WAIT) -> timedelta:
    """`Retry-After` in seconds, held to 1 s to 1 h (review R14-5: never a timedelta
    of a huge number)."""
    try:
        seconds = int(value) if value is not None else int(default.total_seconds())
    except ValueError:
        seconds = int(default.total_seconds())
    longest = int(LONGEST.total_seconds())
    return timedelta(seconds=min(max(seconds, int(SHORTEST.total_seconds())), longest))


def _by_tls(exc: BaseException) -> bool:
    seen: BaseException | None = exc
    for _ in range(8):
        if seen is None:
            return False
        if isinstance(seen, ssl.SSLError):
            return True
        seen = seen.__cause__ or seen.__context__
    return False


class GoogleClient:
    """One provider call's requests, on one guarded HTTP client (`async with`)."""

    def __init__(self, base: str, access: Access) -> None:
        if origin_of(base) not in {origin_of(o) for o in access.origins}:
            raise Unavailable(ORIGIN_REFUSED)
        self.base = base.rstrip("/")
        self.access = access
        self.left = MAX_REQUESTS
        self._ends = time.monotonic() + CALL_SECONDS
        self._http: httpx.AsyncClient | None = None

    def time_left(self) -> float:
        return self._ends - time.monotonic()

    async def __aenter__(self) -> "GoogleClient":
        self._http = egress.client(RULES, timeout=TIMEOUT_SECONDS, proxy=egress_proxy())
        await self._http.__aenter__()
        return self

    async def __aexit__(self, *exc: object) -> None:
        assert self._http is not None
        await self._http.__aexit__(None, None, None)

    async def send(
        self,
        method: str,
        path: str,
        *,
        query: Mapping[str, str] | None = None,
        body: Json | None = None,
        if_match: str | None = None,
        allow: Collection[int] = (),
    ) -> Reply:
        reply = await self._once(method, path, query, body, if_match)
        if reply.status == 401 and self.access.renew is not None:
            await self.access.renew()
            reply = await self._once(method, path, query, body, if_match)
        return self._judged(reply, allow)

    def _judged(self, reply: Reply, allow: Collection[int]) -> Reply:
        status = reply.status
        if 200 <= status < 300 or status in allow:
            return reply
        if status == 401:
            raise NotAuthorized()
        if status == 412:
            raise PreconditionFailed()
        reason = _reason(reply.data)
        if status == 403 and reason in _REFUSED:
            raise NotAuthorized()
        if status == 403 and reason in _QUOTA:
            raise Throttled(QUOTA_WAIT)
        if status == 429 or (status == 403 and reason in _THROTTLED):
            raise Throttled(_wait(reply.retry_after))
        if status in _ONE_OBJECT:
            raise Refused(f"calendar_sync.http_{status}")
        raise Unavailable(f"calendar_sync.http_{status}")

    async def _once(
        self,
        method: str,
        path: str,
        query: Mapping[str, str] | None,
        body: Json | None,
        if_match: str | None,
    ) -> Reply:
        assert self._http is not None
        if self.left <= 0:
            raise Unavailable(OVER_BUDGET)
        remaining = self.time_left()
        if remaining <= 0:
            raise Unavailable("calendar_sync.timeout")
        self.left -= 1
        headers = {
            **self.access.headers,
            "Accept": "application/json",
            "User-Agent": f"{SERVICE_NAME}/{app_version()}",
        }
        if if_match is not None:
            headers["If-Match"] = if_match
        content = json.dumps(body).encode() if body is not None else None
        if content is not None:
            headers["Content-Type"] = "application/json"
        try:
            request = self._http.build_request(
                method,
                f"{self.base}{path}",
                params=query,
                headers=headers,
                content=content,
                timeout=min(TIMEOUT_SECONDS, remaining),
            )
            answer = await self._http.send(request, stream=True)
            try:
                retry_after = answer.headers.get("retry-after")
                raw = await _read(answer)
            finally:
                await answer.aclose()
        except EgressBlocked:
            raise Unavailable("calendar_sync.blocked") from None
        except httpx.TimeoutException:
            raise Unavailable("calendar_sync.timeout") from None
        except httpx.ConnectError as exc:
            code = "calendar_sync.tls" if _by_tls(exc) else "calendar_sync.unreachable"
            raise Unavailable(code) from None
        except httpx.HTTPError:
            raise Unavailable("calendar_sync.unreachable") from None
        return Reply(answer.status_code, _json(raw, answer.status_code), retry_after)


async def _read(answer: httpx.Response) -> bytes:
    chunks, size = [], 0
    async for chunk in answer.aiter_bytes():
        size += len(chunk)
        if size > MAX_BYTES:
            raise Unavailable(TOO_LARGE)
        chunks.append(chunk)
    return b"".join(chunks)


def _json(raw: bytes, status: int) -> Json | None:
    if not raw.strip():
        return None
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):  # nested too deep (review M10b-B-5)
        if 200 <= status < 300:
            raise Unavailable(INVALID) from None
        return None
    if not isinstance(data, dict):
        if 200 <= status < 300:
            raise Unavailable(INVALID)
        return None
    return data
