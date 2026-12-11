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
  `unreachable`, a broken packing `encoding`. Only codes, never the answer's text or
  the access's headers, reach an error or a log.
- The request itself, the bounded read and Google's ways of asking to wait are
  `core/google_transport.py`'s (plan M11 task 2, lifted from here with their
  behaviour); its `google.*` codes become `calendar_sync.*` ones here.
- One client serves one provider call: at most `MAX_REQUESTS` requests (review R14-1,
  R14-11; `left` says how many remain, a request beyond is `Unavailable` with
  `OVER_BUDGET`, which the callers never reach) within `CALL_SECONDS` (each request's
  timeout is cut to what remains; `time_left`), below the engine's limit of a call
  (`context.PROVIDER_CALL_SECONDS`).
"""

import json
import time
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.core import google_transport as transport
from app.modules.calendars.sync.provider import (
    Access,
    NotAuthorized,
    PreconditionFailed,
    Refused,
    Throttled,
    Unavailable,
)

type Json = dict[str, Any]

TIMEOUT_SECONDS = 30.0
CALL_SECONDS = 50.0  # below `context.PROVIDER_CALL_SECONDS`
MAX_REQUESTS = 50
OVER_BUDGET = "calendar_sync.request_budget"
MAX_BYTES = 8 * 1024 * 1024
ORIGIN_REFUSED = "calendar_sync.origin_refused"
TOO_LARGE = "calendar_sync.too_large"
INVALID = "calendar_sync.invalid_answer"
# The transport's failures as the calendar's codes, written out so the frontend's
# scan of `calendar_sync.*` literals sees each (review M11 task 2, R2-5).
TRANSPORT_CODES = {
    "google.blocked": "calendar_sync.blocked",
    "google.timeout": "calendar_sync.timeout",
    "google.tls": "calendar_sync.tls",
    "google.unreachable": "calendar_sync.unreachable",
    "google.encoding": "calendar_sync.encoding",
}
_ONE_OBJECT = {400, 403, 404, 409}


@dataclass(frozen=True, slots=True)
class Reply:
    status: int
    data: Json | None
    retry_after: str | None = None


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}".lower()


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
        self._http = transport.http_client(TIMEOUT_SECONDS)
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
        reason = transport.reason_of(reply.data)
        if status == 403 and reason in transport.REFUSED:
            raise NotAuthorized()
        wait = transport.waiting(status, reason, reply.retry_after)
        if wait is not None:
            raise Throttled(wait)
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
        headers = {**self.access.headers, "Accept": "application/json"}
        if if_match is not None:
            headers["If-Match"] = if_match
        content = json.dumps(body).encode() if body is not None else None
        if content is not None:
            headers["Content-Type"] = "application/json"
        try:
            answer = await transport.send(
                self._http,
                method,
                f"{self.base}{path}",
                params=query,
                headers=headers,
                content=content,
                request_seconds=min(TIMEOUT_SECONDS, remaining),
                max_bytes=MAX_BYTES,
            )
        except transport.TooLarge:
            raise Unavailable(TOO_LARGE) from None
        except transport.GoogleError as failed:
            raise Unavailable(TRANSPORT_CODES.get(failed.code, "calendar_sync.failed")) from None
        return Reply(answer.status, _json(answer.body, answer.status), answer.retry_after)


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
