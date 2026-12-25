"""The transport under Google's REST clients (plan M11 task 2, lifted from the Calendar
client of M10 task 14 with its behaviour): one request through the egress guard, its
answer read bounded, failures as fixed `google.*` codes. `core/google_api.py` builds
calls with an access on it; `calendars/sync/google/client.py` maps the codes to its own.

- `send`: one request through a client from `http_client` (`core/egress.py`: public
  addresses only, https only, the operator's proxy `HERD_AI_EGRESS_PROXY` when set),
  following no redirect (a 3xx comes back as its status), `User-Agent:
  to-herd-cats-ai/<version>`, never the library's. Only `gzip`, `deflate` or no
  encoding are asked for (what httpx asked for before) and taken (deflate zlib-wrapped
  or raw; an answer without a byte is empty whatever it names, R2-1); the answer is
  unpacked here in slices, so at most `max_bytes` are held, counted after unpacking
  (and as sent): beyond is `TooLarge`; with `into` a success is handed on slice by
  slice instead of held (its `Answer.body` empty; a large file, M5 rest task 9). A
  failed connection is `Unavailable` with `google.timeout`, `.blocked`, `.tls` or
  `.unreachable`; a broken packing `google.encoding`.
- `waiting`: Google's ways of asking to wait (429; 403 `rateLimitExceeded`/
  `userRateLimitExceeded` by `Retry-After`, else a minute, held to 1 s to 1 h;
  `quotaExceeded`/`dailyLimitExceeded` an hour).
- Errors carry fixed codes only (`GoogleError.code`), never an answer's text, a URL or
  a header value; nothing here logs.
"""

import ssl
import zlib
from collections.abc import Awaitable, Callable, Mapping, Sequence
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
# Takes a success's bytes as they come, unpacked.
Into = Callable[[bytes], Awaitable[None]]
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
    # A resumable upload's session and how much of it arrived (`modules/backup_drive`).
    location: str | None = field(default=None, repr=False)
    received: str | None = None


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
    params: Mapping[str, str | Sequence[str]] | None = None,
    headers: Mapping[str, str],
    content: bytes | None = None,
    request_seconds: float,
    max_bytes: int,
    error_bytes: int | None = None,
    into: Into | None = None,
) -> Answer:
    """One request on a client from `http_client`; see the module's docstring. With
    `error_bytes` an answer that is no success is read under that cap instead, cut
    there, so its status is judged whatever the caller's cap for content (R2-2); only a
    success goes `into`."""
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
            success = 200 <= answer.status_code < 300
            if error_bytes is not None and not success:
                body = await _read(answer, error_bytes, cut=True)
            else:
                body = await _read(answer, max_bytes, into=into if success else None)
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
    headed = answer.headers.get
    return Answer(
        answer.status_code, body, headed("retry-after"), headed("location"), headed("range")
    )


def _by_tls(exc: BaseException) -> bool:
    seen: BaseException | None = exc
    for _ in range(8):
        if seen is None:
            return False
        if isinstance(seen, ssl.SSLError):
            return True
        seen = seen.__cause__ or seen.__context__
    return False


class _Unpacker:
    """A packed body unpacked in bounded slices: gzip, zlib-wrapped deflate or raw
    deflate (told from the first two bytes, as httpx did; R2-1), never another."""

    def __init__(self, encoding: str) -> None:
        self.held = b""
        self.decoder: zlib._Decompress | None = None
        match encoding:
            case "gzip" | "x-gzip":
                self.decoder = zlib.decompressobj(wbits=zlib.MAX_WBITS | 16)
            case "deflate":
                pass  # chosen once two bytes are in
            case _:
                raise Unavailable("google.encoding")

    def feed(self, raw: bytes, room: int) -> list[bytes]:
        if self.decoder is None:
            self.held += raw
            if len(self.held) < 2:
                return []
            first, second = self.held[0], self.held[1]
            wrapped = first & 0x0F == 8 and ((first << 8) | second) % 31 == 0
            self.decoder = zlib.decompressobj(wbits=zlib.MAX_WBITS if wrapped else -zlib.MAX_WBITS)
            raw, self.held = self.held, b""
        if self.decoder.eof and raw:
            raise Unavailable("google.encoding")
        return _inflate(self.decoder, raw, room)

    def end(self) -> bytes:
        if self.decoder is None or not self.decoder.eof:
            raise Unavailable("google.encoding")
        return self.decoder.flush()


def _unpacker(encoding: str) -> _Unpacker | None:
    name = encoding.strip().lower()
    return None if name in ("", "identity") else _Unpacker(name)


async def _read(
    answer: httpx.Response, limit: int, *, cut: bool = False, into: Into | None = None
) -> bytes:
    """The body, unpacked, at most `limit` bytes (else `TooLarge`, or with `cut` the
    first `limit` bytes), sent in at most `limit` bytes too; a packed stream ends
    exactly where the answer does, and an answer without a byte is empty whatever its
    packing says (R2-1). With `into` each slice goes there and nothing is returned."""
    unpacker = _unpacker(answer.headers.get("content-encoding", ""))
    parts: list[bytes] = []
    size = sent = 0
    async for raw in answer.aiter_raw():
        sent += len(raw)
        if sent > limit and not cut:
            raise TooLarge()
        for chunk in [raw] if unpacker is None else unpacker.feed(raw, limit - size):
            size += len(chunk)
            if size > limit:
                if cut:
                    return b"".join(parts) + chunk[: limit - (size - len(chunk))]
                raise TooLarge()
            if into is None:
                parts.append(chunk)
            elif chunk:
                await into(chunk)
        if cut and sent > limit:
            return b"".join(parts)
    if unpacker is not None and sent:
        end = unpacker.end()
        if into is None:
            parts.append(end)
        elif end:
            await into(end)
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
