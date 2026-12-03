"""Review of M10 task 15 (CalDAV): proofs of the findings R15-1 to R15-7
(`.superpowers/sdd/m10/review-task-15.md`). Each test fails on 4dd5d96.

The server is a client in memory (`Server`: canned answers by the request's kind), so
no network and no database are needed."""

import asyncio
import sys
import tracemalloc
from collections.abc import Callable
from types import FrameType
from xml.sax.saxutils import escape

import pytest

from app.modules.calendars import ical_bounded
from app.modules.calendars.ical.reading import Parsed
from app.modules.calendars.sync import caldav_connect, caldav_xml
from app.modules.calendars.sync.caldav import changes, discovery, hrefs
from app.modules.calendars.sync.caldav.client import Answer, DavClient
from app.modules.calendars.sync.errors import ProviderFailed
from app.modules.calendars.sync.provider import Changes, LinkState, SyncError
from tests.support import ical_hostile, ical_hostile_caps

ORIGIN = "https://dav.test"
WORK = ORIGIN + "/cal/work/"
NS = 'xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"'
MAX_CALLS = 15_000_000  # what one imported file of 5 MiB may cost (test_ical_hostile)


def multistatus(responses: list[str], token: str | None = None) -> bytes:
    held = f"<d:sync-token>{token}</d:sync-token>" if token else ""
    return f"<d:multistatus {NS}>{''.join(responses)}{held}</d:multistatus>".encode()


def listed(segment: str, etag: str = '"1"') -> str:
    return (
        f"<d:response><d:href>/cal/work/{segment}</d:href><d:propstat><d:prop>"
        f"<d:getetag>{escape(etag)}</d:getetag></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
    )


def with_data(segment: str, data: bytes) -> str:
    return (
        f"<d:response><d:href>/cal/work/{segment}</d:href><d:propstat><d:prop>"
        f'<d:getetag>"1"</d:getetag><c:calendar-data>{escape(data.decode())}</c:calendar-data>'
        "</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
    )


class Server:
    """What `changes.read` asks a `DavClient`: the sync report, then the multiget."""

    def __init__(self, report: bytes, multiget: bytes = b"") -> None:
        self.origins = frozenset({ORIGIN})
        self.report, self.multiget = report, multiget

    async def request(self, method: str, url: str, *, body: bytes = b"", **_: object) -> Answer:
        sent = self.multiget if b"calendar-multiget" in body else self.report
        return Answer(207, sent, url, None, None, None)


async def nobody() -> set[str]:
    return set()


async def read(server: Server) -> Changes:
    link = LinkState(WORK, None, "Europe/Berlin")
    return await changes.read(server, link, None, nobody)  # type: ignore[arg-type]


@pytest.fixture
def inline(monkeypatch: pytest.MonkeyPatch) -> None:
    """`asyncio.to_thread` runs in this thread, so its work can be counted."""

    async def run[T](work: Callable[..., T], *args: object) -> T:
        return work(*args)

    monkeypatch.setattr(asyncio, "to_thread", run)


EVENT = (
    b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:%s\r\n"
    b"DTSTART:20261120T080000Z\r\nDTEND:20261120T090000Z\r\nSUMMARY:x\r\n"
    b"END:VEVENT\r\nEND:VCALENDAR\r\n"
)


async def test_a_multiget_answer_is_read_only_for_the_members_asked(
    inline: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R15-1: one member changed, but the server's multiget answers with 50 others
    besides. Only what was asked may cost a parse (fix wave: the page's bodies go to
    the child in one call, `ical_bounded.parse_many_bounded`; counted there)."""
    parses = 0
    real = ical_bounded.parse_many_bounded

    async def counted(bodies: list[bytes], **kwargs: object) -> list[Parsed]:
        nonlocal parses
        parses += len(bodies)
        return await real(bodies, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(ical_bounded, "parse_many_bounded", counted)
    extra = [with_data(f"extra{i}.ics", EVENT % f"e{i}".encode()) for i in range(50)]
    server = Server(
        multistatus([listed("a.ics")], "t1"),
        multistatus([with_data("a.ics", EVENT % b"a"), *extra]),
    )

    found = await read(server)

    assert [i.remote_id for i in found.items] == ["a"]
    assert parses == 1, parses


async def test_one_page_of_hostile_resources_costs_no_more_than_one_file(inline: None) -> None:
    """R15-1: a page of 100 small resources, each built to spend a whole parse budget
    (every `reading.parse` has its own `WORK_LIMIT`), must stay within the work one
    imported file may cost: the page runs in a thread no time limit can stop."""
    shapes = {**ical_hostile.SHAPES, **ical_hostile_caps.SHAPES}
    hostile = shapes["sparse_counted_rules_with_a_far_occurrence"](2000)
    names = [f"m{i:03d}.ics" for i in range(100)]
    server = Server(
        multistatus([listed(n) for n in names], "t1"),
        multistatus([with_data(n, hostile) for n in names]),
    )
    assert len(server.multiget) < caldav_xml.MAX_BYTES
    calls = 0

    def note(frame: FrameType, event: str, arg: object) -> None:
        nonlocal calls
        if event == "call":
            calls += 1
            if calls > MAX_CALLS:
                raise OverflowError("more work than one file may cost")

    sys.setprofile(note)
    try:
        await read(server)
    finally:
        sys.setprofile(None)
    assert calls <= MAX_CALLS


def test_a_flood_of_character_data_costs_no_multiple_of_its_size() -> None:
    """R15-2: an answer at the size limit made of short lines of text reaches the
    character handler once per line and per line break (5.6 million strings in a
    list): about 20 times the answer's size in memory, parsed on the event loop."""
    fill = b"ab\n" * ((caldav_xml.MAX_BYTES - 200) // 3)
    data = b'<d:multistatus xmlns:d="DAV:"><d:response><d:href>' + fill
    data += b"</d:href></d:response></d:multistatus>"
    assert len(data) <= caldav_xml.MAX_BYTES

    tracemalloc.start()
    try:
        try:
            caldav_xml.parse(data)
        except caldav_xml.XmlRefused:
            pass  # refusing it is as good
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()

    assert peak <= 4 * len(data), f"{peak / len(data):.1f} times the answer"


async def test_discovery_from_a_request_ends_within_the_provider_call_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R15-3: `verify` is held to `PROVIDER_CALL_SECONDS`; discovery (up to four
    requests, each answer read to 8 MiB with a limit per read only) has no limit in
    all, so a server that drips its answer holds the request as long as it likes."""

    async def dripping(url: str) -> discovery.Found:
        await asyncio.sleep(3)
        return discovery.Found(ORIGIN, 0)

    monkeypatch.setattr(caldav_connect, "find_origin", dripping)
    monkeypatch.setattr(caldav_connect, "PROVIDER_CALL_SECONDS", 0.05)

    async with asyncio.timeout(1):
        with pytest.raises(ProviderFailed) as failed:
            await caldav_connect.discover(ORIGIN)
    assert failed.value.code == "calendar_sync.timeout"


async def test_a_member_the_multiget_refuses_is_not_taken_as_deleted(inline: None) -> None:
    """R15-4: the sync report lists the member (it exists, with its ETag); the
    multiget answers 403 for it (no read privilege on it, a server's hiccup). That is
    no deletion: the event here must stay."""
    refused = (
        "<d:response><d:href>/cal/work/a.ics</d:href>"
        "<d:status>HTTP/1.1 403 Forbidden</d:status></d:response>"
    )
    server = Server(multistatus([listed("a.ics")], "t1"), multistatus([refused]))

    [item] = (await read(server)).items

    assert not item.deleted


async def test_a_principal_without_an_origin_is_a_provider_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R15-5: a server naming its principal (or a calendar home) at an address with
    no origin we spell (`ftp://…`, `mailto:`) must fail with a code (`SyncError`); the
    `InvalidOrigin` it raises now is a 500 when connecting."""
    principal = (
        "<d:response><d:href>/</d:href><d:propstat><d:prop><d:current-user-principal>"
        "<d:href>ftp://files.example.com/anna/</d:href></d:current-user-principal></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
    )

    async def answer(self: DavClient, method: str, url: str, **_: object) -> Answer:
        return Answer(207, multistatus([principal]), url, None, None, None)

    monkeypatch.setattr(DavClient, "request", answer)

    with pytest.raises(SyncError):
        await discovery.find_calendars(
            ORIGIN, {"Authorization": "Basic eDp5"}, confirmed=frozenset({ORIGIN})
        )


@pytest.mark.parametrize("href", ["/cal/work/%2e%2e", "/cal/work/%2E"])
def test_a_dot_segment_is_no_member(href: str) -> None:
    """R15-6: `%2e%2e` and `%2e` decode to dot segments: the member's address
    (`collection + file_name`) is then the collection's parent or the collection
    itself, and a PUT or DELETE for that "member" goes there."""
    with pytest.raises(hrefs.NotAMember):
        hrefs.member(WORK, href)


@pytest.mark.parametrize("etag", ['"é"', '"' + "x" * 300 + '"', '"a\tb"'])
async def test_an_etag_from_xml_is_held_to_the_headers_rule(inline: None, etag: str) -> None:
    """R15-7: an `ETag` header is dropped unless it is at most 256 printable ASCII
    characters (`client._etag`); `getetag` from a multistatus is taken as it is, then
    stored (over 256: a database error) and sent back as `If-Match` (not ASCII:
    `UnicodeEncodeError` from the HTTP client, no `SyncError`)."""
    server = Server(
        multistatus([listed("a.ics", etag)], "t1"),
        multistatus([with_data("a.ics", EVENT % b"a").replace('"1"', escape(etag))]),
    )

    [item] = (await read(server)).items

    held = item.etag
    assert held is None or (len(held) <= 256 and held.isascii() and held.isprintable()), held
