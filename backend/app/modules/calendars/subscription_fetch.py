"""Fetching a subscription's file (plan M10 decision 11, M9): one GET through the egress
guard, its own redirect loop, the size counted after unpacking.

- Every request goes through `core/egress.py` (the guard dials only checked addresses
  and follows no redirect itself), with the operator's private-host allowance
  `HERD_CALENDAR_ALLOWED_HOSTS` (`subscription_urls.rules_for`).
- Redirects (301, 302, 303, 307, 308) are followed here, at most `MAX_REDIRECTS`, each
  target normalised like a stored address (https only, no user part) and dialled
  through the guard on its own; a fourth is `subscription.too_many_redirects`.
- `If-None-Match` with the stored ETag, only to the stored address's host (a redirect to
  another host is asked without it, and an ETag that host answers is not kept); 304 is
  `NotModified`. Requests name the product (`User-Agent: to-herd-cats-ai/<version>`).
  Only `gzip`, `deflate` and no encoding are asked for and taken; the answer is unpacked
  here, in slices of at most `limit` bytes, so an answer that is small packed and huge
  unpacked stops at the limit (`subscription.too_large`). The bytes as sent count
  against the limit too, and a packed stream must end where the answer ends: anything
  after its end (a second member, padding, garbage) or an answer that ends before it is
  `subscription.encoding`, and reading stops at once.
- A failure is `FetchFailed(code)` with a fixed code, never text of the answer (an
  answer's text could carry an internal page back): the status as a number
  (`subscription.http_404`), or `subscription.timeout`, `.unreachable`, `.tls`,
  `.blocked`, `.redirect_invalid`, `.too_many_redirects`, `.too_large`, `.encoding`.
- No database session is held here; the caller fetches between its transactions.
"""

import asyncio
import ssl
import zlib
from dataclasses import dataclass
from urllib.parse import urljoin

import httpx

from app.core import egress
from app.core.config import Settings
from app.core.egress import EgressBlocked
from app.core.errors import ValidationFailed
from app.core.telemetry import SERVICE_NAME
from app.modules.calendars.subscription_urls import host_of, normalise, rules_for
from app.version import app_version

MAX_REDIRECTS = 3
REDIRECTS = frozenset({301, 302, 303, 307, 308})
TIMEOUT_SECONDS = 30.0  # per connect, read or write
TOTAL_SECONDS = 90.0  # the whole fetch, redirects included
MAX_ETAG_CHARS = 256
ACCEPT = "text/calendar, text/plain;q=0.5, */*;q=0.1"


@dataclass(frozen=True, slots=True)
class Fetched:
    body: bytes
    etag: str | None


@dataclass(frozen=True, slots=True)
class NotModified:
    pass


class FetchFailed(Exception):  # noqa: N818 (an outcome, carried as a code)
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _failed(reason: str) -> FetchFailed:
    return FetchFailed(f"subscription.{reason}")


async def fetch(
    url: str,
    *,
    etag: str | None,
    settings: Settings,
    total_seconds: float = TOTAL_SECONDS,
) -> Fetched | NotModified:
    """The file at `url` (see the module's rules)."""
    try:
        async with asyncio.timeout(total_seconds):
            return await _follow(url, etag, settings)
    except TimeoutError:
        raise _failed("timeout") from None


async def _follow(url: str, etag: str | None, settings: Settings) -> Fetched | NotModified:
    stored_host = host_of(url)
    for _ in range(MAX_REDIRECTS + 1):
        rules, proxy = rules_for(url, settings)
        asked = etag if host_of(url) == stored_host else None  # the ETag is that host's
        async with egress.client(rules, timeout=TIMEOUT_SECONDS, proxy=proxy) as client:
            outcome = await _get(client, url, asked, settings)
        if isinstance(outcome, Fetched) and host_of(url) != stored_host:
            return Fetched(outcome.body, None)  # another host's ETag is never sent back
        if not isinstance(outcome, str):
            return outcome
        url = outcome
    raise _failed("too_many_redirects")


def _headers(etag: str | None) -> dict[str, str]:
    headers = {
        "Accept": ACCEPT,
        "Accept-Encoding": "gzip, deflate",
        # the product, never the HTTP library and its version (review M10a)
        "User-Agent": f"{SERVICE_NAME}/{app_version()}",
    }
    if etag is not None:
        headers["If-None-Match"] = etag
    return headers


async def _get(
    client: httpx.AsyncClient, url: str, etag: str | None, settings: Settings
) -> Fetched | NotModified | str:
    """One request: the outcome, or the next address of a redirect."""
    try:
        async with client.stream("GET", url, headers=_headers(etag)) as answer:
            if answer.status_code in REDIRECTS:
                return _target(url, answer.headers.get("location"), settings)
            if answer.status_code == 304 and etag is not None:
                return NotModified()
            if answer.status_code != 200:
                raise _failed(f"http_{answer.status_code}")
            body = await _read(answer, settings.calendar_import_max_bytes)
            return Fetched(body, _etag(answer.headers.get("etag")))
    except EgressBlocked:
        raise _failed("blocked") from None
    except httpx.TimeoutException:
        raise _failed("timeout") from None
    except httpx.ConnectError as exc:
        raise _failed("tls" if _by_tls(exc) else "unreachable") from None
    except httpx.HTTPError:
        raise _failed("unreachable") from None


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


def _target(url: str, location: str | None, settings: Settings) -> str:
    if not location:
        raise _failed("redirect_invalid")
    try:
        return normalise(urljoin(url, location), settings)
    except ValidationFailed as refused:
        reason = "blocked" if refused.code == "subscription.url_private" else "redirect_invalid"
        raise _failed(reason) from None


def _etag(value: str | None) -> str | None:
    if value is None or len(value) > MAX_ETAG_CHARS or not value.isascii():
        return None
    return value if value.isprintable() else None


def _decoder(encoding: str) -> "zlib._Decompress | None":
    match encoding.strip().lower():
        case "" | "identity":
            return None
        case "gzip" | "x-gzip":
            return zlib.decompressobj(wbits=zlib.MAX_WBITS | 16)
        case "deflate":
            return zlib.decompressobj()
    raise _failed("encoding")


async def _read(answer: httpx.Response, limit: int) -> bytes:
    """The body, unpacked, at most `limit` bytes (else `subscription.too_large`), sent
    in at most `limit` bytes too; a packed stream ends exactly where the answer does
    (else `subscription.encoding`)."""
    declared = answer.headers.get("content-length")
    if (
        declared is not None
        and declared.isdigit()
        and int(declared) > limit
        and not (answer.headers.get("content-encoding"))
    ):
        raise _failed("too_large")
    decoder = _decoder(answer.headers.get("content-encoding", ""))
    parts: list[bytes] = []
    size = sent = 0
    async for raw in answer.aiter_raw():
        sent += len(raw)
        if sent > limit:
            raise _failed("too_large")
        if decoder is not None and decoder.eof and raw:
            raise _failed("encoding")  # bytes after the packed stream's end
        chunks = [raw] if decoder is None else _inflate(decoder, raw, limit - size)
        for chunk in chunks:
            size += len(chunk)
            if size > limit:
                raise _failed("too_large")
            parts.append(chunk)
    if decoder is not None:
        if not decoder.eof:
            raise _failed("encoding")  # the answer ended inside the packed stream
        try:
            tail = decoder.flush()
        except zlib.error:
            raise _failed("encoding") from None
        size += len(tail)
        if size > limit:
            raise _failed("too_large")
        parts.append(tail)
    return b"".join(parts)


def _inflate(decoder: "zlib._Decompress", data: bytes, room: int) -> list[bytes]:
    """`data` unpacked in slices: never more than `room` + 1 bytes are made from it,
    so a small packed chunk cannot grow past the limit in memory."""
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
                raise _failed("encoding")  # bytes after the packed stream's end
            data = decoder.unconsumed_tail
    except zlib.error:
        raise _failed("encoding") from None
    return out
