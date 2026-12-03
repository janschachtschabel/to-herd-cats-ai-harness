"""One WebDAV request to a CalDAV server (plan M10 task 15, decision 18, I14).

- Every request goes through `core/egress.py` (the guard dials only checked addresses
  and follows no redirect) with the operator's allowance `HERD_CALENDAR_ALLOWED_HOSTS`
  (`hrefs.rules`: plain `http` only for a listed host); it names the product
  (`User-Agent: to-herd-cats-ai/<version>`), never the library.
- The person's access (`authorization`, the whole `Authorization` value) goes only to
  an address on one of the confirmed origins (`hrefs.within`); a request elsewhere
  with an access is refused before anything is sent (`OUTSIDE`). Without an access
  (discovery before she confirmed) nothing of hers is sent at all.
- `follow`: redirects are followed here, at most `MAX_REDIRECTS`, each target judged
  as an origin a person could confirm (`hrefs.origin`: private `calendar_sync.
  redirect_blocked`, else `redirect_invalid`) and, with an access, only within the
  confirmed origins (else the redirect itself is the answer, for the caller to judge).
- The answer's body is read up to `caldav_xml.MAX_BYTES`, or the caller's smaller
  `limit` (`calendar_sync.too_large` beyond), unpacked by nobody (`Accept-Encoding:
  identity`; any other encoding is `calendar_sync.encoding`).
- Failures carry a code, never text of the answer: `calendar_sync.timeout`,
  `.unreachable`, `.tls`, `.blocked`; `check` maps a status: 401 `NotAuthorized`, 429
  and 503 `Throttled` (its `Retry-After` in seconds, else `DEFAULT_WAIT`, at most a
  day), any other `calendar_sync.http_<status>`.
"""

import asyncio
import ssl
from dataclasses import dataclass
from datetime import timedelta
from urllib.parse import urljoin

import httpx

from app.core import egress
from app.core.config import Settings, get_settings
from app.core.egress import EgressBlocked
from app.core.telemetry import SERVICE_NAME
from app.modules.calendars.sync.caldav import hrefs
from app.modules.calendars.sync.caldav_xml import MAX_BYTES
from app.modules.calendars.sync.provider import NotAuthorized, Throttled, Unavailable
from app.version import app_version

MAX_REDIRECTS = 3
REDIRECTS = frozenset({301, 302, 303, 307, 308})
TIMEOUT_SECONDS = 30.0  # per connect, read or write
OUTSIDE = "calendar_sync.href_outside"
DEFAULT_WAIT = timedelta(minutes=5)
LONGEST_WAIT = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class Answer:
    status: int
    body: bytes
    url: str  # where it came from (after redirects)
    etag: str | None
    location: str | None
    retry_after: str | None


def etag_value(value: str | None) -> str | None:
    """An ETag we keep and send back (`If-Match`): at most 256 printable ASCII
    characters, from a header or from XML alike (review R15-7); else None."""
    if value is None or len(value) > 256 or not value.isascii() or not value.isprintable():
        return None
    return value


def _by_tls(exc: BaseException) -> bool:
    """Whether a failed connection failed in its TLS handshake (a certificate)."""
    seen: BaseException | None = exc
    for _ in range(8):
        if seen is None:
            return False
        if isinstance(seen, ssl.SSLError):
            return True
        seen = seen.__cause__ or seen.__context__
    return False


def _failed(reason: str) -> Unavailable:
    return Unavailable(f"calendar_sync.{reason}")


class DavClient:
    def __init__(
        self,
        origins: tuple[str, ...] | frozenset[str],
        authorization: str | None,
        settings: Settings | None = None,
    ) -> None:
        self.origins = frozenset(origins)
        self._authorization = authorization
        self.settings = settings or get_settings()

    def __repr__(self) -> str:  # never the access
        return f"DavClient(origins={sorted(self.origins)})"

    async def request(
        self,
        method: str,
        url: str,
        *,
        body: bytes | None = None,
        depth: str | None = None,
        headers: dict[str, str] | None = None,
        follow: bool = False,
        limit: int = MAX_BYTES,
    ) -> Answer:
        """`limit`: the most bytes of the answer read (`calendar_sync.too_large`)."""
        for _ in range(MAX_REDIRECTS + 1):
            answer = await self._once(method, url, body, depth, headers or {}, limit)
            if not follow or answer.status not in REDIRECTS:
                return answer
            target = self.target(url, answer.location)
            if self._authorization is not None and not hrefs.within(target, self.origins):
                return answer  # never followed off the confirmed origins with her access
            url = target
        raise _failed("too_many_redirects")

    def target(self, url: str, location: str | None) -> str:
        if not location:
            raise _failed("redirect_invalid")
        target = urljoin(url, location)
        try:
            hrefs.origin(target, self.settings)
        except hrefs.OriginRefused as refused:
            private = refused.code == "calendar_sync.origin_private"
            raise _failed("redirect_blocked" if private else "redirect_invalid") from None
        return target

    def _headers(self, url: str, depth: str | None, extra: dict[str, str]) -> dict[str, str]:
        sent = {
            "Accept-Encoding": "identity",
            "User-Agent": f"{SERVICE_NAME}/{app_version()}",
            **extra,
        }
        if depth is not None:
            sent["Depth"] = depth
        if self._authorization is not None:
            if not hrefs.within(url, self.origins):
                raise Unavailable(OUTSIDE)
            sent["Authorization"] = self._authorization
        return sent

    async def _once(
        self,
        method: str,
        url: str,
        body: bytes | None,
        depth: str | None,
        extra: dict[str, str],
        limit: int,
    ) -> Answer:
        sent = self._headers(url, depth, extra)
        if body is not None:
            sent.setdefault("Content-Type", 'application/xml; charset="utf-8"')
        rules, proxy = hrefs.rules(url, self.settings)
        try:
            async with (
                egress.client(rules, timeout=TIMEOUT_SECONDS, proxy=proxy) as client,
                client.stream(method, url, content=body, headers=sent) as answer,
            ):
                data = await _read(answer, limit)
                return Answer(
                    answer.status_code,
                    data,
                    url,
                    etag_value(answer.headers.get("etag")),
                    answer.headers.get("location"),
                    answer.headers.get("retry-after"),
                )
        except EgressBlocked:
            raise _failed("blocked") from None
        except (httpx.TimeoutException, TimeoutError):
            raise _failed("timeout") from None
        except httpx.ConnectError as exc:
            raise _failed("tls" if _by_tls(exc) else "unreachable") from None
        except httpx.HTTPError:
            raise _failed("unreachable") from None


async def _read(answer: httpx.Response, limit: int) -> bytes:
    if answer.headers.get("content-encoding", "identity").strip().lower() != "identity":
        raise _failed("encoding")
    declared = answer.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > min(limit, MAX_BYTES):
        raise _failed("too_large")
    parts: list[bytes] = []
    size = 0
    async for raw in answer.aiter_raw():
        size += len(raw)
        if size > min(limit, MAX_BYTES):
            raise _failed("too_large")
        parts.append(raw)
        await asyncio.sleep(0)
    return b"".join(parts)


def _wait(value: str | None) -> timedelta:
    """`Retry-After` in seconds, held to 1 s to `LONGEST_WAIT`; its digits bounded
    before they are a number (review M10b-B-5: never an `OverflowError` or the
    interpreter's digit limit)."""
    digits = value.strip() if value is not None else ""
    if not (digits.isascii() and digits.isdigit()):
        return DEFAULT_WAIT
    longest = int(LONGEST_WAIT.total_seconds())
    seconds = longest if len(digits) > len(str(longest)) else min(int(digits), longest)
    return max(timedelta(seconds=seconds), timedelta(seconds=1))


def check(answer: Answer, *ok: int) -> Answer:
    """The answer when its status is one of `ok`; else its failure."""
    if answer.status in ok:
        return answer
    if answer.status == 401:
        raise NotAuthorized()
    if answer.status in (429, 503):
        raise Throttled(_wait(answer.retry_after))
    raise Unavailable(f"calendar_sync.http_{answer.status}")
