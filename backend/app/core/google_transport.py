"""The transport under Google's REST clients (plan M11 task 2, lifted from the Calendar
client of M10 task 14 with its behaviour): one request through the egress guard, its
answer read bounded, failures as fixed `google.*` codes. `core/google_api.py` builds
calls with an access on it; `calendars/sync/google/client.py` maps the codes to its own.

- `send`: one request through a client from `http_client` (`core/egress.py`: public
  addresses only, https only, the operator's proxy `HERD_AI_EGRESS_PROXY` when set),
  following no redirect (a 3xx comes back as its status), `User-Agent:
  to-herd-cats-ai/<version>`, never the library's. Only `gzip`, `deflate` or no
  encoding are asked for (what httpx asked for before) and taken; the answer is
  unpacked here in slices, so at most `max_bytes` are held, counted after unpacking
  (and as sent): beyond is `TooLarge`. A failed connection is `Unavailable` with
  `google.timeout`, `.blocked`, `.tls` or `.unreachable`; a broken packing
  `google.encoding`.
- `waiting`: Google's ways of asking to wait (429; 403 `rateLimitExceeded`/
  `userRateLimitExceeded` by `Retry-After`, else a minute, held to 1 s to 1 h;
  `quotaExceeded`/`dailyLimitExceeded` an hour).
- Errors carry fixed codes only (`GoogleError.code`), never an answer's text, a URL or
  a header value; nothing here logs.
"""

import ssl
import zlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import timedelta

import httpx

from app.core import egress
from app.core.config import get_settings
from app.core.egress import EgressBlocked, EgressRules
from app.core.telemetry import SERVICE_NAME
from app.version import app_version

RULES = EgressRules(allow_private=False, allow_http=False)
ACCEPT_ENCODING = "gzip, deflate"
WAIT = timedelta(minutes=1)
QUOTA_WAIT = timedelta(hours=1)
SHORTEST, LONGEST = timedelta(seconds=1), timedelta(hours=1)
THROTTLED = frozenset({"rateLimitExceeded", "userRateLimitExceeded"})
QUOTA = frozenset({"quotaExceeded", "dailyLimitExceeded"})
REFUSED = frozenset({"insufficientPermissions", "authError"})


class GoogleError(Exception):
    """A failure with a fixed code (`google.*`), never text of an answer."""

    code = "google.failed"

    def __init__(self, code: str | None = None) -> None:
        if code is not None:
            self.code = code
        super().__init__(self.code)


class NotAuthorized(GoogleError):
    code = "google.not_authorized"


class Unavailable(GoogleError):
    code = "google.unavailable"


class TooLarge(GoogleError):
    code = "google.too_large"


class Throttled(GoogleError):
    code = "google.throttled"

    def __init__(self, retry_after: timedelta) -> None:
        self.retry_after = retry_after
        super().__init__()


@dataclass(frozen=True, slots=True)
class Answer:
    status: int
    body: bytes = field(repr=False)
    retry_after: str | None = None


def reason_of(data: object) -> str | None:
    """Google's first error reason (`error.errors[0].reason`), if any."""
    error = data.get("error") if isinstance(data, Mapping) else None
    errors = error.get("errors") if isinstance(error, Mapping) else None
    first = errors[0] if isinstance(errors, list) and errors else None
    reason = first.get("reason") if isinstance(first, Mapping) else None
    return reason if isinstance(reason, str) else None


def wait_of(value: str | None, default: timedelta = WAIT) -> timedelta:
    """`Retry-After` in seconds, held to 1 s to 1 h (review R14-5: never a timedelta
    of a huge number)."""
    try:
        seconds = int(value) if value is not None else int(default.total_seconds())
    except ValueError:
        seconds = int(default.total_seconds())
    longest = int(LONGEST.total_seconds())
    return timedelta(seconds=min(max(seconds, int(SHORTEST.total_seconds())), longest))


def waiting(status: int, reason: str | None, retry_after: str | None) -> timedelta | None:
    """How long Google asks to wait, or None when the answer is no throttling."""
    if status == 403 and reason in QUOTA:
        return QUOTA_WAIT
    if status == 429 or (status == 403 and reason in THROTTLED):
        return wait_of(retry_after)
    return None


def http_client(timeout: float) -> httpx.AsyncClient:
    proxy = get_settings().ai_egress_proxy
    return egress.client(
        RULES,
        timeout=timeout,
        proxy=proxy.get_secret_value() if proxy is not None else None,
    )


async def send(
    http: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    params: Mapping[str, str] | None = None,
    headers: Mapping[str, str],
    content: bytes | None = None,
    request_seconds: float,
    max_bytes: int,
) -> Answer:
    """One request on a client from `http_client`; see the module's docstring."""
    sent = {
        **headers,
        "Accept-Encoding": ACCEPT_ENCODING,
        "User-Agent": f"{SERVICE_NAME}/{app_version()}",
    }
    try:
        request = http.build_request(
            method, url, params=params, headers=sent, content=content, timeout=request_seconds
        )
        answer = await http.send(request, stream=True)
        try:
            body = await _read(answer, max_bytes)
        finally:
            await answer.aclose()
    except EgressBlocked:
        raise Unavailable("google.blocked") from None
    except httpx.TimeoutException:
        raise Unavailable("google.timeout") from None
    except httpx.ConnectError as exc:
        raise Unavailable("google.tls" if _by_tls(exc) else "google.unreachable") from None
    except httpx.HTTPError:
        raise Unavailable("google.unreachable") from None
    return Answer(answer.status_code, body, answer.headers.get("retry-after"))


def _by_tls(exc: BaseException) -> bool:
    seen: BaseException | None = exc
    for _ in range(8):
        if seen is None:
            return False
        if isinstance(seen, ssl.SSLError):
            return True
        seen = seen.__cause__ or seen.__context__
    return False


def _decoder(encoding: str) -> "zlib._Decompress | None":
    match encoding.strip().lower():
        case "" | "identity":
            return None
        case "gzip" | "x-gzip":
            return zlib.decompressobj(wbits=zlib.MAX_WBITS | 16)
        case "deflate":
            return zlib.decompressobj()
    raise Unavailable("google.encoding")


async def _read(answer: httpx.Response, limit: int) -> bytes:
    """The body, unpacked, at most `limit` bytes (else `TooLarge`), sent in at most
    `limit` bytes too; a packed stream ends exactly where the answer does."""
    decoder = _decoder(answer.headers.get("content-encoding", ""))
    parts: list[bytes] = []
    size = sent = 0
    async for raw in answer.aiter_raw():
        sent += len(raw)
        if sent > limit:
            raise TooLarge()
        if decoder is not None and decoder.eof and raw:
            raise Unavailable("google.encoding")
        for chunk in [raw] if decoder is None else _inflate(decoder, raw, limit - size):
            size += len(chunk)
            if size > limit:
                raise TooLarge()
            parts.append(chunk)
    if decoder is not None:
        if not decoder.eof:
            raise Unavailable("google.encoding")
        parts.append(decoder.flush())
    return b"".join(parts)


def _inflate(decoder: "zlib._Decompress", data: bytes, room: int) -> list[bytes]:
    """`data` unpacked in slices: never more than `room` + 1 bytes are made from it."""
    out: list[bytes] = []
    made = 0
    try:
        while data:
            chunk = decoder.decompress(data, max(room - made, 0) + 1)
            out.append(chunk)
            made += len(chunk)
            if made > room:
                return out
            if decoder.unused_data:
                raise Unavailable("google.encoding")
            data = decoder.unconsumed_tail
    except zlib.error:
        raise Unavailable("google.encoding") from None
    return out
