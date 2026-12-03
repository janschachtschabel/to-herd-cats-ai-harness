"""A local CalDAV server for tests (plan M10 task 15, decision 19: never the real
network): PROPFIND (principal, calendar home, calendars), `sync-collection` (RFC 6578)
with tokens and 404 members, `calendar-multiget`, GET/PUT/DELETE with ETags and
`If-Match`/`If-None-Match`, Basic authentication, the well-known redirect (RFC 6764).

The switches of real servers (`Switches`): `no_sync_collection`, `put_without_etag`
(iCloud, some Nextcloud apps: the client must read after writing), `rewrites_body`
(stores objects in its own form, and so answers a PUT without an ETag),
`truncates_report` (507 after N changes), `href_on_another_host`, `odd_hrefs`
(percent-encoded otherwise), `no_uid_conflict` (a PUT of a UID another member holds),
`home_host` (the calendar home on a second host, as iCloud). Every request is logged
with its host, path and headers, so a test asserts what went where.

https for `NAMES` in one certificate; the fixture `caldav_egress`
(`tests/factories_caldav.py`) resolves them (`private.test` to a private address no
stub listens on) and trusts the certificate.
"""

import base64
import socket
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from app.modules.calendars.sync import caldav_xml
from tests.support import caldav_stub_dav as dav
from tests.support.caldav_stub_dav import Member, StubCalendar
from tests.support.openai_stub import self_signed

NAMES = ["dav.test", "home.test", "other.test", "private.test"]
PRINCIPAL = "/dav/principals/anna/"
HOME = "/dav/calendars/anna/"
WORK = HOME + "work/"
METHODS = ["GET", "PUT", "DELETE", "PROPFIND", "REPORT", "OPTIONS"]


@dataclass
class Switches:
    no_sync_collection: bool = False
    put_without_etag: bool = False
    rewrites_body: bool = False
    truncates_report: int | None = None
    href_on_another_host: bool = False
    odd_hrefs: bool = False
    no_uid_conflict: bool = False
    home_host: str = "dav.test"
    invalid_token_status: int = 403


@dataclass
class Logged:
    method: str
    host: str
    path: str
    headers: dict[str, str]


@dataclass
class CalDavState:
    port: int = 0
    user: str = "user"  # `factories_purposes.BASIC` is this access
    password: str = "app-password"
    switches: Switches = field(default_factory=Switches)
    redirects: dict[tuple[str, str], str] = field(default_factory=dict)
    calendars: dict[str, StubCalendar] = field(default_factory=dict)
    addresses: list[str] = field(default_factory=list)
    counter: int = 0
    log: list[Logged] = field(default_factory=list)
    lock: threading.RLock = field(default_factory=threading.RLock)

    def reset(self) -> None:
        with self.lock:
            self.switches = Switches()
            self.redirects = {("dav.test", "/.well-known/caldav"): "/dav/"}
            self.calendars = {
                WORK: StubCalendar(WORK, "Arbeit"),
                HOME + "tasks/": StubCalendar(HOME + "tasks/", "Aufgaben", ("VTODO",)),
            }
            self.addresses = ["mailto:anna@example.com", "/dav/principals/anna/"]
            self.counter, self.log = 0, []

    def url(self, path: str, host: str = "dav.test") -> str:
        return f"https://{host}:{self.port}{path}"

    @property
    def origin(self) -> str:
        return f"https://dav.test:{self.port}"

    @property
    def authorization(self) -> str:
        return base64.b64encode(f"{self.user}:{self.password}".encode()).decode()

    def tick(self) -> int:
        self.counter += 1
        return self.counter

    def put(self, segment: str, body: bytes, calendar: str = WORK) -> str:
        """A member as the server's other clients make or change it; its ETag."""
        with self.lock:
            n = self.tick()
            self.calendars[calendar].members[segment] = Member(body, f'"e{n}"', n)
            return f'"e{n}"'

    def remove(self, segment: str, calendar: str = WORK) -> None:
        with self.lock:
            member = self.calendars[calendar].members[segment]
            member.deleted, member.changed = True, self.tick()

    def expire_tokens(self, calendar: str = WORK) -> None:
        with self.lock:
            self.calendars[calendar].expired_below = self.counter + 1

    def requests(self, method: str | None = None) -> list[Logged]:
        with self.lock:
            return [r for r in self.log if method is None or r.method == method]


def _calendar_of(state: CalDavState, host: str, path: str) -> StubCalendar | None:
    if host != state.switches.home_host:
        return None
    for cal in state.calendars.values():
        if unquote(path).startswith(unquote(cal.path)):
            return cal
    return None


def _href(state: CalDavState, cal: StubCalendar, segment: str) -> str:
    path = cal.path + quote(segment)
    return dav.odd(path) if state.switches.odd_hrefs else path


def _propfind(state: CalDavState, host: str, path: str, depth: str) -> Response:
    principal = f"<d:current-user-principal><d:href>{PRINCIPAL}</d:href></d:current-user-principal>"
    if host == "dav.test" and path in ("/", "/dav/"):
        return _207([dav.response(path, principal)])
    if host == "dav.test" and path == PRINCIPAL:
        home = HOME if state.switches.home_host == "dav.test" else state.url(HOME, "home.test")
        addresses = "".join(f"<d:href>{a}</d:href>" for a in state.addresses)
        props = (
            f"{principal}<c:calendar-home-set><d:href>{home}</d:href></c:calendar-home-set>"
            f"<c:calendar-user-address-set>{addresses}</c:calendar-user-address-set>"
        )
        return _207([dav.response(path, props)])
    if host == state.switches.home_host and path == HOME:
        found = [dav.response(HOME, "<d:resourcetype><d:collection/></d:resourcetype>")]
        if depth == "1":
            inbox = "<d:resourcetype><d:collection/><c:schedule-inbox/></d:resourcetype>"
            found.append(dav.response(HOME + "inbox/", inbox))
            found += [dav.response(c.path, dav.calendar_props(c)) for c in state.calendars.values()]
        return _207(found)
    cal = _calendar_of(state, host, path)
    if cal is not None and unquote(path) == unquote(cal.path):
        return _207([dav.response(cal.path, dav.calendar_props(cal))])
    if cal is not None and (seg := dav.segment_of(path, cal)) and seg in cal.live():
        return _207([dav.response(path, f"<d:getetag>{cal.live()[seg].etag}</d:getetag>")])
    return Response(status_code=404)


def _207(responses: list[str], token: str | None = None) -> Response:
    return Response(dav.multistatus(responses, token), status_code=207, media_type="text/xml")


def _sync(state: CalDavState, cal: StubCalendar, path: str, token: str) -> Response:
    if not cal.sync:
        return Response(dav.error("<d:supported-report/>"), status_code=403)
    since: int | None = None
    if token:
        number = token.rsplit("/", 1)[-1]
        if not token.startswith("https://dav.test/sync/") or not number.isdigit():
            number = "-1"
        since = int(number)
        if since < cal.expired_below:
            status = state.switches.invalid_token_status
            return Response(dav.error("<d:valid-sync-token/>"), status_code=status)
    changed = sorted(
        (m.changed, seg, m)
        for seg, m in cal.members.items()
        if (since is None and not m.deleted) or (since is not None and m.changed > since)
    )
    end = state.counter
    responses: list[str] = []
    limit = state.switches.truncates_report
    if limit is not None and len(changed) > limit:
        changed = changed[:limit]
        end = changed[-1][0]
        responses.append(dav.response(path, status=507))
    for _, seg, m in changed:
        href = _href(state, cal, seg)
        etag = f"<d:getetag>{m.etag}</d:getetag>"
        responses.append(dav.response(href, status=404) if m.deleted else dav.response(href, etag))
    if state.switches.href_on_another_host:
        foreign = state.url(cal.path + "foreign.ics", "other.test")
        responses.append(dav.response(foreign, '<d:getetag>"x"</d:getetag>'))
    return _207(responses, f"https://dav.test/sync/{end}")


def _multiget(state: CalDavState, cal: StubCalendar, hrefs: list[str]) -> Response:
    out = []
    for href in hrefs:
        seg = dav.segment_of(urlsplit(href).path, cal)
        member = cal.live().get(seg or "")
        if member is None:
            out.append(dav.response(href, status=404))
            continue
        data = caldav_xml.escape(member.body.decode())
        props = f"<d:getetag>{member.etag}</d:getetag><c:calendar-data>{data}</c:calendar-data>"
        out.append(dav.response(_href(state, cal, seg or ""), props))
    return _207(out)


def _report(state: CalDavState, host: str, path: str, body: bytes) -> Response:
    cal = _calendar_of(state, host, path)
    if cal is None:
        return Response(status_code=404)
    root = caldav_xml.parse(body)
    if root.name == (caldav_xml.DAV, "sync-collection"):
        token = root.find(caldav_xml.DAV, "sync-token")
        return _sync(state, cal, path, token.text if token is not None else "")
    return _multiget(state, cal, [h.text for h in root.all(caldav_xml.DAV, "href")])


def _member(state: CalDavState, request: Request, host: str, body: bytes) -> Response:
    path = request.url.path
    cal = _calendar_of(state, host, path)
    seg = dav.segment_of(path, cal) if cal is not None else None
    if cal is None or seg is None:
        return Response(status_code=404)
    held = cal.live().get(seg)
    if request.method == "GET":
        if held is None:
            return Response(status_code=404)
        return Response(held.body, headers={"etag": held.etag}, media_type="text/calendar")
    match = request.headers.get("if-match")
    if match is not None and (held is None or held.etag != match):
        return Response(status_code=412)
    if request.method == "DELETE":
        if held is None:
            return Response(status_code=404)
        state.remove(seg, cal.path)
        return Response(status_code=204)
    if request.headers.get("if-none-match") == "*" and held is not None:
        return Response(status_code=412)
    uid = dav.uid_of(body)
    taken = [s for s, m in cal.live().items() if s != seg and dav.uid_of(m.body) == uid]
    if state.switches.no_uid_conflict and taken:
        inner = (
            f"<c:no-uid-conflict><d:href>{cal.path + quote(taken[0])}</d:href></c:no-uid-conflict>"
        )
        return Response(dav.error(inner), status_code=409)
    etag = state.put(seg, dav.rewritten(body) if state.switches.rewrites_body else body, cal.path)
    quiet = state.switches.put_without_etag or state.switches.rewrites_body
    return Response(
        status_code=201 if held is None else 204, headers={} if quiet else {"etag": etag}
    )


def build_app(state: CalDavState) -> Starlette:
    async def any_path(request: Request) -> Response:
        host = (request.headers.get("host") or "").rsplit(":", 1)[0]
        path = request.url.path
        body = await request.body()
        with state.lock:
            headers = {k.lower(): v for k, v in request.headers.items()}
            state.log.append(Logged(request.method, host, path, headers))
            if (host, path) in state.redirects:
                return Response(status_code=301, headers={"location": state.redirects[host, path]})
            if path.startswith("/.well-known/"):
                return Response(status_code=404)
            if headers.get("authorization") != f"Basic {state.authorization}":
                return Response(status_code=401, headers={"www-authenticate": 'Basic realm="x"'})
            if request.method == "PROPFIND":
                return _propfind(state, host, path, headers.get("depth", "0"))
            if request.method == "REPORT":
                return _report(state, host, path, body)
            return _member(state, request, host, body)

    return Starlette(routes=[Route("/{path:path}", any_path, methods=METHODS)])


class CalDavStub:
    """The stub on 127.0.0.1 in a thread of its own, serving https for `NAMES`."""

    def __init__(self) -> None:
        self.state = CalDavState()
        self._dir = tempfile.TemporaryDirectory()
        self.cert_path, key_path = self_signed(Path(self._dir.name), NAMES)
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._socket.bind(("127.0.0.1", 0))
        self.state.port = self._socket.getsockname()[1]
        config = uvicorn.Config(
            build_app(self.state),
            log_config=None,
            log_level=None,
            access_log=False,
            ssl_certfile=str(self.cert_path),
            ssl_keyfile=str(key_path),
            timeout_graceful_shutdown=1,
        )
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(
            target=self._server.run, kwargs={"sockets": [self._socket]}, daemon=True
        )

    def start(self) -> "CalDavStub":
        self.state.reset()
        self._thread.start()
        for _ in range(500):
            if self._server.started:
                return self
            threading.Event().wait(0.01)
        raise RuntimeError("stub did not start")

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=5)
        self._socket.close()
        self._dir.cleanup()
