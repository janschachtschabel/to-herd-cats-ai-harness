"""One notion of "the same origin" for connectors (review of M10 task 13a, R13a-2).

A secret goes only to the origin it was given for (`connectors/moving.py`), and a
calendar access records the origin it was given for (`purposes.create_personal`).
Both compare the one spelling `origin_of` gives: `https://host[:port]` with

- https only (every connector's server and OAuth endpoint is https, `core/egress.py`);
- the host lower case, a trailing dot dropped, each label 1 to 63 letters, digits,
  hyphens or underscores (an internal service name may carry one), not starting or
  ending with a hyphen, at most 253 characters; a name with other letters
  IDNA-encoded (`bücher.example` is `xn--bcher-kva.example`); no space, percent sign,
  delimiter or any other character;
- a name whose last label is a number is an IPv4 address in dotted decimal, nothing
  else (`127.1`, `0x7f.0.0.1` and `2130706433` are refused: one host, one spelling);
- an IPv6 address in brackets, compressed and lower case, never with a zone;
- https's own port 443 dropped, any other port 1 to 65535 kept as a number;
- no user information.

Anything else raises `InvalidOrigin`: there is no "same" for what has no spelling.

`plain_http` (M10 task 15, a CalDAV server the operator lists in
`HERD_CALENDAR_ALLOWED_HOSTS`): `http://host[:port]` is spelled too, its own port 80
dropped; whether such an origin may be used is the caller's to judge. `moving` never
asks for it.

`mail_origin_of` (M11) spells a mailbox password's origin, `imaps://host:port` and the
like, with the same host rules; `host_spelling` spells a bare host by them."""

import ipaddress
import re
from urllib.parse import urlsplit

_LABEL = re.compile(r"[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?")
_HTTPS_PORT = 443
_DEFAULT_PORTS = {"https": _HTTPS_PORT, "http": 80}
_MAX_HOST_CHARS = 253


class InvalidOrigin(ValueError):
    """The URL names no https origin `origin_of` can spell."""


def origin_of(url: str, *, plain_http: bool = False) -> str:
    """The canonical origin of an https URL (its path, query and fragment ignored)."""
    if any(c.isspace() or not c.isprintable() for c in url):
        raise InvalidOrigin(url)
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise InvalidOrigin(url) from None
    netloc = parts.netloc
    schemes = ("https", "http") if plain_http else ("https",)
    if parts.scheme not in schemes or "@" in netloc or not parts.hostname:
        raise InvalidOrigin(url)
    if netloc.startswith("["):
        host = _ipv6(parts.hostname, url)
    else:
        host = _name(parts.hostname, url)
    if port == 0:
        raise InvalidOrigin(url)
    default = _DEFAULT_PORTS[parts.scheme]
    return f"{parts.scheme}://{host}" + ("" if port in (None, default) else f":{port}")


MAIL_SCHEMES = frozenset({"imaps", "imap", "smtps", "smtp"})


def mail_origin_of(url: str) -> str:
    """A mailbox password's origin (plan M11 task 1, review R1-3): `scheme://host:port`
    with a scheme of `MAIL_SCHEMES`, the host spelled as `origin_of` spells it and the
    port named (1 to 65535); a user part, path, query or fragment (even an empty `?`
    or `#`) is refused, as anything else: the origin goes into the audit entry."""
    if any(c.isspace() or not c.isprintable() for c in url):
        raise InvalidOrigin(url)
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise InvalidOrigin(url) from None
    netloc = parts.netloc
    whole = url == f"{parts.scheme}://{netloc}"
    if not whole or parts.scheme not in MAIL_SCHEMES or "@" in netloc or not parts.hostname:
        raise InvalidOrigin(url)
    if port is None or port == 0:
        raise InvalidOrigin(url)
    if netloc.startswith("["):
        host = _ipv6(parts.hostname, url)
    else:
        host = _name(parts.hostname, url)
    return f"{parts.scheme}://{host}:{port}"


def same_origin(a: str, b: str, *, plain_http: bool = False) -> bool:
    """Whether two URLs name one origin; one that has no spelling is no other's."""
    try:
        return origin_of(a, plain_http=plain_http) == origin_of(b, plain_http=plain_http)
    except InvalidOrigin:
        return False


def _ipv6(host: str, url: str) -> str:
    if "%" in host:
        raise InvalidOrigin(url)  # a zone names an interface of this machine
    try:
        address = ipaddress.IPv6Address(host)
    except ValueError:
        raise InvalidOrigin(url) from None
    return f"[{address.compressed}]"


def _name(host: str, url: str) -> str:
    bare = host.lower().removesuffix(".")
    try:
        ascii_host = bare.encode("idna").decode("ascii")
    except UnicodeError:
        raise InvalidOrigin(url) from None
    labels = ascii_host.split(".")
    if len(ascii_host) > _MAX_HOST_CHARS or not all(_LABEL.fullmatch(x) for x in labels):
        raise InvalidOrigin(url)
    if labels[-1].isdigit():
        try:
            return str(ipaddress.IPv4Address(ascii_host))
        except ValueError:
            raise InvalidOrigin(url) from None
    return ascii_host


def host_spelling(host: str) -> str:
    """A bare host as the origins spell it (M11 task 11, a mailbox's servers): a name
    by the rules above, an IPv4 address, or an IPv6 address with or without its
    brackets, spelled in them; anything else raises `InvalidOrigin`."""
    if not host or any(c.isspace() or not c.isprintable() for c in host):
        raise InvalidOrigin(host)
    if host.startswith("[") != host.endswith("]"):
        raise InvalidOrigin(host)
    if host.startswith("[") or ":" in host:
        return _ipv6(host.removeprefix("[").removesuffix("]"), host)
    return _name(host, host)
