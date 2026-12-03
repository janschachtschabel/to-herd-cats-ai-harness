"""Where a CalDAV server's addresses point (plan M10 task 15, decision 18, I14): pure
but for the operator's allowance.

- `same`: one resource, however its href is percent-encoded (`%7E` and `~`, `%c3%a9`
  and `é`, `%2f` and `%2F` are each one spelling; an encoded slash is no slash); host
  names compared as `connectors.origins.origin_of` spells them.
- `within`: an absolute address on one of the confirmed origins (`calendar_account.
  origins`); a person's access goes nowhere else.
- `origin`: the origin of an address a person gives or a server redirects to: `https`;
  plain `http` only for a host the operator lists in `HERD_CALENDAR_ALLOWED_HOSTS` (an
  in-house server), else `calendar_sync.origin_not_https`; a literal private address
  or `localhost` only when listed (`calendar_sync.origin_private`); anything without a
  spelling `calendar_sync.origin_invalid`. `rules` gives the egress rules for an
  address (`http` allowed only for such a host).
- `member`: a member of a calendar collection is one segment right below its path on
  its origin; anything else is not read (`NotAMember`, its reason counted:
  `href_on_another_host`, `href_outside`).
- Remote ids: a member's remote id is its segment without `.ics` (the file names we
  make: `file_name(<our event id and generation>)`, never the UID, which is not safe
  as a file name), or the segment with `/` appended when it has no `.ics` (a segment
  never holds a plain `/`): one to one both ways.
"""

from dataclasses import replace
from urllib.parse import quote, unquote_to_bytes, urljoin, urlsplit

from app.core.config import Settings
from app.core.egress import EgressRules
from app.core.egress_allowance import parse_allowance
from app.core.errors import ValidationFailed
from app.modules.calendars import subscription_urls
from app.modules.connectors.origins import InvalidOrigin, origin_of

_SAFE = "-._~!$&'()*+,;=:@"
_SUFFIX = ".ics"


class OriginRefused(Exception):  # noqa: N818 (a verdict, carried as a code)
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class NotAMember(Exception):  # noqa: N818 (a verdict, carried as a reason)
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def spelled(url: str) -> str:
    """The origin of an `https` or `http` address in its one spelling (`InvalidOrigin`
    otherwise); no policy (see `origin`)."""
    parts = urlsplit(url)
    if parts.scheme == "https":
        return origin_of(url)
    if parts.scheme != "http":
        raise InvalidOrigin(url)
    if "@" in parts.netloc:
        raise InvalidOrigin(url)
    try:
        port = parts.port
    except ValueError:
        raise InvalidOrigin(url) from None
    if port == 0:
        raise InvalidOrigin(url)
    host = origin_of(f"https://{_host_part(parts.netloc)}").removeprefix("https://")
    return f"http://{host}" + ("" if port in (None, 80) else f":{port}")


def _host_part(netloc: str) -> str:
    if netloc.startswith("["):
        return netloc[: netloc.find("]") + 1]
    return netloc.rsplit(":", 1)[0] if netloc.count(":") == 1 else netloc


def canonical_path(path: str) -> str:
    return "/".join(quote(unquote_to_bytes(part), safe=_SAFE) for part in path.split("/"))


def canonical(href: str) -> str:
    """An address or a path in its one spelling (no query, no fragment)."""
    parts = urlsplit(href)
    path = canonical_path(parts.path)
    if not parts.scheme and not parts.netloc:
        return path
    try:
        return spelled(href) + path
    except InvalidOrigin:
        return href


def same(a: str, b: str) -> bool:
    return canonical(a) == canonical(b)


def within(url: str, origins: tuple[str, ...] | list[str] | frozenset[str]) -> bool:
    try:
        return spelled(url) in origins
    except (InvalidOrigin, ValueError):
        return False


def origin(url: str, settings: Settings) -> str:
    """The origin a person may confirm (see the module's rules)."""
    try:
        parts = urlsplit(url.strip())
        found = spelled(url.strip())
    except (InvalidOrigin, ValueError):
        if url.strip().lower().startswith("http://"):
            raise OriginRefused("calendar_sync.origin_not_https") from None
        raise OriginRefused("calendar_sync.origin_invalid") from None
    allowance = parse_allowance(settings.calendar_allowed_hosts, "HERD_CALENDAR_ALLOWED_HOSTS")
    if parts.scheme == "http" and not allowance.covers(found):
        raise OriginRefused("calendar_sync.origin_not_https")
    try:
        subscription_urls.normalise(found.replace("http://", "https://", 1), settings)
    except ValidationFailed as refused:
        private = refused.code == "subscription.url_private"
        code = "calendar_sync.origin_private" if private else "calendar_sync.origin_invalid"
        raise OriginRefused(code) from None
    return found


def rules(url: str, settings: Settings) -> tuple[EgressRules, str | None]:
    """The egress rules and proxy for a request to `url`."""
    found, proxy = subscription_urls.rules_for(url, settings)
    allowance = parse_allowance(settings.calendar_allowed_hosts, "HERD_CALENDAR_ALLOWED_HOSTS")
    if urlsplit(url).scheme == "http" and allowance.covers(url):
        found = replace(found, allow_http=True)
    return found, proxy


def member(collection: str, href: str) -> str:
    """The segment of a member of `collection` (an absolute address ending in `/`)."""
    target = urljoin(collection, href)
    try:
        if spelled(target) != spelled(collection):
            raise NotAMember("href_on_another_host")
    except (InvalidOrigin, ValueError):
        raise NotAMember("href_outside") from None
    home = canonical_path(urlsplit(collection).path)
    home = home if home.endswith("/") else home + "/"
    path = canonical_path(urlsplit(target).path)
    rest = path[len(home) :] if path.startswith(home) else ""
    if not rest or "/" in rest:
        raise NotAMember("href_outside")
    return rest


def remote_id(segment: str) -> str:
    if segment.endswith(_SUFFIX) and len(segment) > len(_SUFFIX):
        return segment[: -len(_SUFFIX)]
    return segment + "/"


def file_name(remote: str) -> str:
    """The segment of the member with that remote id (one we make: `<id>.ics`)."""
    if remote.endswith("/"):
        return remote[:-1]
    return quote(unquote_to_bytes(remote), safe=_SAFE) + _SUFFIX
