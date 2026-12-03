"""The CalDAV stub's data and its WebDAV answers (plan M10 task 15, decision 19): the
calendars, their members with ETags and change numbers, and the 207 bodies a server
writes. The server around it: `caldav_stub.py`."""

import re
from dataclasses import dataclass, field
from urllib.parse import quote, unquote

from app.modules.calendars.sync.caldav_xml import escape

D, C = "DAV:", "urn:ietf:params:xml:ns:caldav"
HEAD = '<?xml version="1.0" encoding="utf-8"?>\n'
SPACES = f'xmlns:d="{D}" xmlns:c="{C}"'


@dataclass
class Member:
    body: bytes
    etag: str
    changed: int
    deleted: bool = False


@dataclass
class StubCalendar:
    path: str  # ends with "/"
    name: str
    components: tuple[str, ...] = ("VEVENT",)
    writable: bool = True
    sync: bool = True  # offers sync-collection
    members: dict[str, Member] = field(default_factory=dict)  # by decoded segment
    expired_below: int = 0  # tokens below this change number are no longer valid

    def live(self) -> dict[str, Member]:
        return {name: m for name, m in self.members.items() if not m.deleted}


def uid_of(body: bytes) -> str | None:
    found = re.search(rb"^UID:(.*?)\r?$", body, re.MULTILINE)
    return found.group(1).decode() if found else None


def segment_of(path: str, calendar: StubCalendar) -> str | None:
    """The decoded member name of `path` (any encoding) in `calendar`, if a member."""
    decoded, home = unquote(path), unquote(calendar.path)
    if not decoded.startswith(home):
        return None
    rest = decoded[len(home) :]
    return rest if rest and "/" not in rest else None


def odd(path: str) -> str:
    """The same path written another way: unreserved characters percent-encoded with
    lower-case hex digits (a server's own spelling, RFC 3986 6.2.2)."""
    out = []
    for ch in path:
        if ch in "~-":
            out.append(f"%{ord(ch):02x}")
        else:
            out.append(quote(ch, safe="/:@"))
    return "".join(out)


def response(href: str, props: str = "", missing: str = "", status: int | None = None) -> str:
    parts = [f"<d:response><d:href>{escape(href)}</d:href>"]
    if status is not None:
        parts.append(f"<d:status>HTTP/1.1 {status} X</d:status>")
    if props:
        parts.append(f"<d:propstat><d:prop>{props}</d:prop>")
        parts.append("<d:status>HTTP/1.1 200 OK</d:status></d:propstat>")
    if missing:
        parts.append(f"<d:propstat><d:prop>{missing}</d:prop>")
        parts.append("<d:status>HTTP/1.1 404 Not Found</d:status></d:propstat>")
    parts.append("</d:response>")
    return "".join(parts)


def multistatus(responses: list[str], token: str | None = None) -> bytes:
    held = f"<d:sync-token>{escape(token)}</d:sync-token>" if token is not None else ""
    return f"{HEAD}<d:multistatus {SPACES}>{''.join(responses)}{held}</d:multistatus>".encode()


def error(inner: str) -> bytes:
    return f"{HEAD}<d:error {SPACES}>{inner}</d:error>".encode()


def calendar_props(cal: StubCalendar) -> str:
    comps = "".join(f'<c:comp name="{c}"/>' for c in cal.components)
    reports = "<d:supported-report><d:report><c:calendar-multiget/></d:report></d:supported-report>"
    if cal.sync:
        reports += (
            "<d:supported-report><d:report><d:sync-collection/></d:report></d:supported-report>"
        )
    privilege = "<d:write/>" if cal.writable else "<d:read/>"
    zone = (
        "BEGIN:VCALENDAR\r\nBEGIN:VTIMEZONE\r\nTZID:Europe/Berlin\r\nEND:VTIMEZONE\r\nEND:VCALENDAR"
    )
    return (
        "<d:resourcetype><d:collection/><c:calendar/></d:resourcetype>"
        f"<d:displayname>{escape(cal.name)}</d:displayname>"
        f"<c:supported-calendar-component-set>{comps}</c:supported-calendar-component-set>"
        f"<d:supported-report-set>{reports}</d:supported-report-set>"
        f"<d:current-user-privilege-set><d:privilege>{privilege}</d:privilege>"
        "</d:current-user-privilege-set>"
        f"<c:calendar-timezone>{escape(zone)}</c:calendar-timezone>"
    )


def rewritten(body: bytes) -> bytes:
    """What a server that stores objects in its own form makes of a body: the same
    content, other text (its own PRODID, a property of its own, other folding)."""
    text = body.decode().replace("\r\n ", "")  # unfolded
    text = re.sub(r"PRODID:[^\r\n]*", "PRODID:-//Stub Server//Its Own//EN", text)
    text = text.replace("BEGIN:VEVENT\r\n", "BEGIN:VEVENT\r\nX-STUB-SEEN:1\r\n", 1)
    return text.encode()
