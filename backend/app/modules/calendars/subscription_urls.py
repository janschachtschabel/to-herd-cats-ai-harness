"""A subscription's address (plan M10 decision 11, M9): what may be stored and dialled.

- `webcal://` and `webcals://` are `https://` (the scheme calendar apps hand out); any
  other scheme but `https` is refused (`subscription.url_not_https`), and so is an
  address that carries a user part (`subscription.url_credentials`: such addresses put
  a password where logs and proxies see it; a calendar that needs one is a CalDAV
  account, Task 15).
- The host is written in its IDNA form, lower case; the fragment is dropped; the
  path and query stay as given (a subscription's address often holds its secret in
  them, so the whole address is stored `enc:` and shown by its host alone, `host_of`).
- At most `MAX_URL_CHARS` printable ASCII characters (the `enc:` rule), a host of at
  most `MAX_HOST_CHARS` (DNS's limit; `calendar_subscription.host` holds 255) and a
  port from 1, else `subscription.url_invalid`; a host written as a private or reserved address is
  refused at once (`subscription.url_private`) unless the operator allows it
  (`HERD_CALENDAR_ALLOWED_HOSTS`); names are judged when dialled (`core/egress.py`).

`rules` gives the egress rules and proxy for an address: a host the operator listed
is dialled directly, past the egress proxy meant for the outside (as for MCP and OAuth).
"""

import re
from urllib.parse import SplitResult, urlsplit, urlunsplit

from app.core.config import Settings
from app.core.egress import EgressBlocked, EgressRules, check_address, literal_address
from app.core.egress_allowance import parse_allowance
from app.core.errors import ValidationFailed
from app.modules.ai.provider import egress_proxy

MAX_URL_CHARS = 2048
MAX_HOST_CHARS = 253
_PRINTABLE = re.compile(r"[\x21-\x7e]+")
_RULES = EgressRules(allow_private=False, allow_http=False)
_SCHEMES = {"https": "https", "webcal": "https", "webcals": "https"}


def _invalid(code: str = "subscription.url_invalid") -> ValidationFailed:
    return ValidationFailed("The address cannot be subscribed to", code=code)


def _host(parts: SplitResult) -> str:
    host = parts.hostname
    if not host:
        raise _invalid()
    try:
        name = host.rstrip(".").encode("idna").decode("ascii").lower()
    except UnicodeError:
        raise _invalid() from None
    if not name or len(name) > MAX_HOST_CHARS:
        raise _invalid()
    return f"[{name}]" if ":" in name else name


def normalise(raw: str, settings: Settings) -> str:
    """The address as stored and dialled (see the module's rules); 422 otherwise."""
    text = raw.strip()
    if not text or any(c.isspace() or not c.isprintable() for c in text):
        raise _invalid()
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        raise _invalid() from None
    scheme = _SCHEMES.get(parts.scheme.lower())
    if scheme is None:
        raise _invalid("subscription.url_not_https")
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        raise _invalid("subscription.url_credentials")
    host = _host(parts)
    if port == 0:
        raise _invalid()
    netloc = host if port is None or port == 443 else f"{host}:{port}"
    url = urlunsplit((scheme, netloc, parts.path or "/", parts.query, ""))
    if len(url) > MAX_URL_CHARS or not _PRINTABLE.fullmatch(url):
        raise _invalid()
    _check_literal(host.strip("[]"), settings)
    return url


def _check_literal(host: str, settings: Settings) -> None:
    address = literal_address(host)
    bare = host.lower()
    if address is None and not (bare == "localhost" or bare.endswith(".localhost")):
        return
    rules, _ = rules_for(f"https://{host}/", settings)
    if address is None:
        if bare not in rules.private_hosts:
            raise _invalid("subscription.url_private")
        return
    try:
        check_address(address, rules)
    except EgressBlocked:
        raise _invalid("subscription.url_private") from None


def host_of(url: str) -> str:
    """The host alone, as the interface shows a subscription (never path or query)."""
    return (urlsplit(url).hostname or "").lower()


def rules_for(url: str, settings: Settings) -> tuple[EgressRules, str | None]:
    """The egress rules and proxy for a request to `url`."""
    allowance = parse_allowance(settings.calendar_allowed_hosts, "HERD_CALENDAR_ALLOWED_HOSTS")
    return allowance.rules(_RULES), None if allowance.covers(url) else egress_proxy()
