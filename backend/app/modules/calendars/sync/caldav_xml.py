"""WebDAV XML for CalDAV (plan M10 task 15; RFC 4918, 4791, 6578): the one module that
reads a server's XML, and the request bodies we send.

What a server sends is untrusted (global constraints): it is read with the standard
library's expat, hardened here, never with a parser that resolves anything:
- no document type at all (`<!DOCTYPE …>` is refused as it starts, so no entity can be
  declared: no "billion laughs", no external entity, no DTD fetched), no parameter
  entities, no external entity references, and an undefined entity is expat's own
  error; any of it is `XmlRefused`;
- bounded: at most `MAX_BYTES` (the client reads no more either; more is
  `calendar_sync.xml_too_large`), `MAX_DEPTH` levels, `MAX_ELEMENTS` elements and
  `MAX_TEXT` characters of text kept, delivered in runs of up to `TEXT_RUN` (expat's
  `buffer_text`: one piece per run of text, never one per line, review R15-2), and
  whitespace before an element's first text is not kept;
- parsed off the event loop by its callers (`read_multistatus`, `read_error`: a
  thread), in the API and the worker alike;
- a refusal carries a code, never a byte of the document.

The plan named `defusedxml`; expat with these handlers does what it would here, with no
new dependency (`tests/test_caldav_xml.py` holds the hostile shapes).

`multistatus` reads a 207 answer into its responses (an href, the response's own status,
the properties of its 2xx propstats) and its `sync-token`; `error` the precondition
body of a refused request (lenient: None when it is no XML). The request bodies escape
what they carry.
"""

import asyncio
from dataclasses import dataclass, field
from xml.parsers import expat

DAV = "DAV:"
CALDAV = "urn:ietf:params:xml:ns:caldav"
CALENDARSERVER = "http://calendarserver.org/ns/"
MAX_BYTES = 8 * 1024 * 1024
MAX_DEPTH = 32
MAX_ELEMENTS = 250_000
MAX_TEXT = MAX_BYTES  # characters of text kept for one answer
TEXT_RUN = 64 * 1024  # characters expat gathers before it hands text over

type Name = tuple[str, str]  # (namespace, local name)


class XmlRefused(Exception):  # noqa: N818 (a verdict, carried as a code)
    def __init__(self, reason: str) -> None:
        self.code = f"calendar_sync.xml_{reason}"
        super().__init__(self.code)


@dataclass(slots=True)
class Node:
    name: Name
    attributes: dict[str, str] = field(default_factory=dict)  # by local name
    parts: list[str] = field(default_factory=list)
    children: list["Node"] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "".join(self.parts).strip()

    def find(self, namespace: str, local: str) -> "Node | None":
        return next((c for c in self.children if c.name == (namespace, local)), None)

    def all(self, namespace: str, local: str) -> list["Node"]:
        """Every element of that name below this one, at any depth, in order."""
        found: list[Node] = []
        stack = list(reversed(self.children))
        while stack:
            node = stack.pop()
            if node.name == (namespace, local):
                found.append(node)
            stack.extend(reversed(node.children))
        return found


def _name(raw: str) -> Name:
    namespace, _, local = raw.rpartition(" ")
    return namespace, local


def _refuse(*_: object) -> int:
    raise XmlRefused("refused")


def parse(data: bytes) -> Node:
    """The document's root element (see the module's rules)."""
    if len(data) > MAX_BYTES:
        raise XmlRefused("too_large")
    parser = expat.ParserCreate(namespace_separator=" ")
    parser.buffer_text = True
    parser.buffer_size = TEXT_RUN
    parser.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    parser.StartDoctypeDeclHandler = _refuse
    parser.EntityDeclHandler = _refuse
    parser.UnparsedEntityDeclHandler = _refuse
    parser.NotationDeclHandler = _refuse
    parser.ExternalEntityRefHandler = _refuse
    stack: list[Node] = []
    roots: list[Node] = []
    count = 0
    kept = 0

    def start(raw: str, attributes: dict[str, str]) -> None:
        nonlocal count
        count += 1
        if count > MAX_ELEMENTS or len(stack) >= MAX_DEPTH:
            raise XmlRefused("too_large")
        node = Node(_name(raw), {_name(k)[1]: v for k, v in attributes.items()})
        (stack[-1].children if stack else roots).append(node)
        stack.append(node)

    def end(_raw: str) -> None:
        stack.pop()

    def characters(text: str) -> None:
        nonlocal kept
        if not stack or not (stack[-1].parts or text.strip()):
            return
        kept += len(text)
        if kept > MAX_TEXT:
            raise XmlRefused("too_large")
        stack[-1].parts.append(text)

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = characters
    try:
        parser.Parse(data, True)
    except expat.ExpatError:
        raise XmlRefused("invalid") from None
    if len(roots) != 1:
        raise XmlRefused("invalid")
    return roots[0]


@dataclass(frozen=True, slots=True)
class Response:
    href: str
    status: int | None  # the response's own status (a member gone: 404), else None
    props: dict[Name, Node]  # of its 2xx propstats

    def text(self, namespace: str, local: str) -> str | None:
        found = self.props.get((namespace, local))
        return None if found is None else found.text

    def prop(self, namespace: str, local: str) -> Node | None:
        return self.props.get((namespace, local))


@dataclass(frozen=True, slots=True)
class Multistatus:
    responses: list[Response]
    sync_token: str | None


def status_of(line: str) -> int | None:
    """`HTTP/1.1 404 Not Found` → 404."""
    parts = line.split()
    if len(parts) >= 2 and parts[1].isdigit() and len(parts[1]) == 3:
        return int(parts[1])
    return None


def _response(node: Node) -> Response | None:
    href = node.find(DAV, "href")
    if href is None or not href.text:
        return None
    own = node.find(DAV, "status")
    props: dict[Name, Node] = {}
    for propstat in (c for c in node.children if c.name == (DAV, "propstat")):
        status, prop = propstat.find(DAV, "status"), propstat.find(DAV, "prop")
        code = status_of(status.text) if status is not None else None
        if prop is not None and code is not None and 200 <= code < 300:
            props.update((c.name, c) for c in prop.children)
    return Response(href.text, status_of(own.text) if own is not None else None, props)


def multistatus(data: bytes) -> Multistatus:
    root = parse(data)
    if root.name != (DAV, "multistatus"):
        raise XmlRefused("invalid")
    responses = [
        found
        for child in root.children
        if child.name == (DAV, "response") and (found := _response(child)) is not None
    ]
    token = root.find(DAV, "sync-token")
    return Multistatus(responses, token.text if token is not None and token.text else None)


def error(data: bytes) -> Node | None:
    """A refused request's `DAV:error` body, if it is one."""
    try:
        root = parse(data)
    except XmlRefused:
        return None
    return root if root.name == (DAV, "error") else None


async def read_multistatus(data: bytes) -> Multistatus:
    """`multistatus` in a thread (never on the event loop, review R15-2)."""
    return await asyncio.to_thread(multistatus, data)


async def read_error(data: bytes) -> Node | None:
    """`error` in a thread."""
    return await asyncio.to_thread(error, data)


# -- request bodies -------------------------------------------------------------------

_PREFIXES = {DAV: "d", CALDAV: "c", CALENDARSERVER: "cs"}
_HEAD = '<?xml version="1.0" encoding="utf-8"?>\n'
_SPACES = " ".join(f'xmlns:{p}="{ns}"' for ns, p in _PREFIXES.items())


def escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def _props(names: list[Name]) -> str:
    return "<d:prop>" + "".join(f"<{_PREFIXES[ns]}:{local}/>" for ns, local in names) + "</d:prop>"


def propfind(names: list[Name]) -> bytes:
    return f"{_HEAD}<d:propfind {_SPACES}>{_props(names)}</d:propfind>".encode()


def sync_collection(token: str | None) -> bytes:
    """RFC 6578 3.2: what changed since `token` (None: every member), ETags only."""
    held = f"<d:sync-token>{escape(token)}</d:sync-token>" if token else "<d:sync-token/>"
    body = (
        f"<d:sync-collection {_SPACES}>{held}<d:sync-level>1</d:sync-level>"
        f"{_props([(DAV, 'getetag')])}</d:sync-collection>"
    )
    return f"{_HEAD}{body}".encode()


def multiget(hrefs: list[str]) -> bytes:
    """RFC 4791 7.9: these members' ETags and calendar data."""
    named = "".join(f"<d:href>{escape(h)}</d:href>" for h in hrefs)
    props = _props([(DAV, "getetag"), (CALDAV, "calendar-data")])
    return f"{_HEAD}<c:calendar-multiget {_SPACES}>{props}{named}</c:calendar-multiget>".encode()
