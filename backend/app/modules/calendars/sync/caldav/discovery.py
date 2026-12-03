"""Finding a CalDAV server and the calendars of an access (plan M10 task 15, RFC 6764
and 4791, decision 18, I14).

- `find_origin(url)`: the address a person gives, judged as an origin she may confirm
  (`hrefs.origin`); then `/.well-known/caldav` asked **without any credentials**,
  following its redirects (at most `client.MAX_REDIRECTS`, each target judged so:
  `calendar_sync.redirect_blocked` for a private one); the origin where they end is
  the one shown to her and fixed on the account before her password is sent. A server
  without the well-known address is the given address's origin. Each answer is read up
  to `DISCOVERY_BYTES` (64 KiB, review R15-3; the caller holds it to the provider call
  limit, `caldav_connect.discover`).
- `find_calendars(origin, headers, *, confirmed)`: with her access, sent only to the
  `confirmed` origins (`client.DavClient`): the principal (`current-user-principal`
  of the well-known address, else of `/`; a redirect off the confirmed origins is not
  followed), its `calendar-home-set` and `calendar-user-address-set`, and the home's
  collections that are calendars holding `VEVENT` (none named: every component). A
  home (or principal) on an origin she did not confirm is named in `other_hosts` and
  never asked (iCloud's second host). Only calendars that offer `sync-collection`
  (RFC 6578) are listed; `sync_collection` is False when there are calendars of
  events and none offers it (connecting is then refused,
  `calendar_sync.caldav_no_sync_collection`, decision 13). `addresses`: her
  `mailto:` addresses, folded (`organiser_is_self` compares an event's ORGANIZER).
  A refused access is `NotAuthorized`; a principal or home at an address with no origin
  we spell is `calendar_sync.caldav_href_invalid` (review R15-5). XML answers are read
  in a thread (`caldav_xml.read_multistatus`).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import unquote, urljoin, urlsplit

from app.core.config import Settings, get_settings
from app.modules.calendars.attendee_models import fold_address
from app.modules.calendars.sync.caldav import hrefs
from app.modules.calendars.sync.caldav.client import MAX_REDIRECTS, REDIRECTS, DavClient, check
from app.modules.calendars.sync.caldav_xml import (
    CALDAV,
    DAV,
    Multistatus,
    Response,
    XmlRefused,
    propfind,
    read_multistatus,
)
from app.modules.calendars.sync.provider import RemoteCalendar, Unavailable
from app.modules.connectors.origins import InvalidOrigin

WELL_KNOWN = "/.well-known/caldav"
DISCOVERY_BYTES = 64 * 1024
HREF_INVALID = "calendar_sync.caldav_href_invalid"
_WRITE = {"write", "write-content", "all"}
_PRINCIPAL = propfind([(DAV, "current-user-principal")])
_HOMES = propfind([(CALDAV, "calendar-home-set"), (CALDAV, "calendar-user-address-set")])
_COLLECTIONS = propfind(
    [
        (DAV, "resourcetype"),
        (DAV, "displayname"),
        (CALDAV, "supported-calendar-component-set"),
        (DAV, "supported-report-set"),
        (DAV, "current-user-privilege-set"),
        (CALDAV, "calendar-timezone"),
    ]
)


class DiscoveryFailed(Exception):  # noqa: N818 (a verdict, carried as a code)
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class Found:
    origin: str
    redirects: int


@dataclass(frozen=True, slots=True)
class Discovered:
    calendars: list[RemoteCalendar]
    other_hosts: set[str] = field(default_factory=set)
    sync_collection: bool = True
    addresses: set[str] = field(default_factory=set)


async def find_origin(url: str, *, settings: Settings | None = None) -> Found:
    settings = settings or get_settings()
    try:
        start = hrefs.origin(url, settings)
    except hrefs.OriginRefused as refused:
        raise DiscoveryFailed(refused.code) from None
    client = DavClient(frozenset(), None, settings)
    target = start + WELL_KNOWN
    for redirects in range(MAX_REDIRECTS + 1):
        try:
            answer = await client.request(
                "PROPFIND", target, body=_PRINCIPAL, depth="0", limit=DISCOVERY_BYTES
            )
            if answer.status not in REDIRECTS:
                if answer.status >= 500:
                    raise DiscoveryFailed(f"calendar_sync.http_{answer.status}")
                return Found(hrefs.spelled(target), redirects)
            target = client.target(target, answer.location)
        except Unavailable as failed:
            blocked = redirects and failed.code == "calendar_sync.blocked"
            raise DiscoveryFailed(
                "calendar_sync.redirect_blocked" if blocked else failed.code
            ) from None
    raise DiscoveryFailed("calendar_sync.too_many_redirects")


async def _read(answer_body: bytes) -> Multistatus:
    try:
        return await read_multistatus(answer_body)
    except XmlRefused as refused:
        raise Unavailable(refused.code) from None


def _spelled(url: str) -> str:
    try:
        return hrefs.spelled(url)
    except (InvalidOrigin, ValueError):
        raise Unavailable(HREF_INVALID) from None


async def _principal(client: DavClient, origin: str) -> str | None:
    for path in (WELL_KNOWN, "/"):
        answer = await client.request(
            "PROPFIND", origin + path, body=_PRINCIPAL, depth="0", follow=True
        )
        if answer.status == 401:
            check(answer)
        if answer.status != 207:
            continue
        for response in (await _read(answer.body)).responses:
            found = response.prop(DAV, "current-user-principal")
            href = found.find(DAV, "href") if found is not None else None
            if href is not None and href.text:
                return urljoin(answer.url, href.text)
    return None


def _calendar(base: str, response: Response) -> tuple[bool, RemoteCalendar | None]:
    """Whether it is a calendar of events, and the calendar if it offers sync."""
    kind = response.prop(DAV, "resourcetype")
    if kind is None or kind.find(CALDAV, "calendar") is None:
        return False, None
    components = response.prop(CALDAV, "supported-calendar-component-set")
    names = (
        {c.attributes.get("name", "").upper() for c in components.children} if components else None
    )
    if names is not None and "VEVENT" not in names:
        return False, None
    reports = response.prop(DAV, "supported-report-set")
    if reports is None or not reports.all(DAV, "sync-collection"):
        return True, None
    url = urljoin(base, response.href)
    url = url if url.endswith("/") else url + "/"
    privileges = response.prop(DAV, "current-user-privilege-set")
    writable = privileges is None or any(
        p.name[0] == DAV and p.name[1] in _WRITE
        for privilege in privileges.all(DAV, "privilege")
        for p in privilege.children
    )
    segment = urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]
    name = response.text(DAV, "displayname") or unquote(segment)
    return True, RemoteCalendar(hrefs.canonical(url), name, writable, _zone(response))


def _zone(response: Response) -> str | None:
    text = response.text(CALDAV, "calendar-timezone") or ""
    for line in text.splitlines():
        if line.upper().startswith("TZID:"):
            return line[5:].strip() or None
    return None


async def _principal_props(
    client: DavClient, origin: str, confirmed: frozenset[str]
) -> tuple[list[str], set[str], str | None]:
    """The principal's calendar homes and addresses, or the origin of a principal she
    did not confirm (never asked)."""
    principal = await _principal(client, origin)
    if principal is None:
        raise Unavailable("calendar_sync.caldav_no_principal")
    if not hrefs.within(principal, confirmed):
        return [], set(), _spelled(principal)
    answer = check(
        await client.request("PROPFIND", principal, body=_HOMES, depth="0", follow=True), 207
    )
    homes: list[str] = []
    addresses: set[str] = set()
    for response in (await _read(answer.body)).responses:
        home_set = response.prop(CALDAV, "calendar-home-set")
        homes += (
            [urljoin(answer.url, h.text) for h in home_set.all(DAV, "href")] if home_set else []
        )
        found = response.prop(CALDAV, "calendar-user-address-set")
        for href in found.all(DAV, "href") if found is not None else []:
            if href.text.lower().startswith("mailto:"):
                addresses.add(fold_address(href.text[7:]))
    return homes, addresses, None


async def addresses_of(
    origin: str, headers: Mapping[str, str], *, confirmed: frozenset[str]
) -> set[str]:
    """Her `calendar-user-address-set` (`mailto:` addresses, folded)."""
    client = DavClient(confirmed, headers.get("Authorization"))
    return (await _principal_props(client, origin, confirmed))[1]


async def find_calendars(
    origin: str,
    headers: Mapping[str, str],
    *,
    confirmed: frozenset[str],
    settings: Settings | None = None,
) -> Discovered:
    client = DavClient(confirmed, headers.get("Authorization"), settings)
    homes, addresses, elsewhere = await _principal_props(client, origin, confirmed)
    seen = Discovered([], {elsewhere} if elsewhere else set(), addresses=addresses)
    events = 0
    for home in homes:
        if not hrefs.within(home, confirmed):
            seen.other_hosts.add(_spelled(home))
            continue
        listed = check(
            await client.request("PROPFIND", home, body=_COLLECTIONS, depth="1", follow=True), 207
        )
        for response in (await _read(listed.body)).responses:
            holds_events, calendar = _calendar(listed.url, response)
            events += holds_events
            if calendar is not None and hrefs.within(calendar.remote_id, confirmed):
                seen.calendars.append(calendar)
    calendars = sorted({c.remote_id: c for c in seen.calendars}.values(), key=lambda c: c.remote_id)
    return Discovered(calendars, seen.other_hosts, bool(calendars) or not events, addresses)
