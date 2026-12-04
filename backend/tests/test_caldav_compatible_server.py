"""The CalDAV provider against a real server (plan M10 task 15): runs only with
`HERD_TEST_CALDAV_URL` (where discovery starts), `HERD_TEST_CALDAV_USER` and
`HERD_TEST_CALDAV_PASSWORD` set, else skipped. CI runs it against Radicale (a test
process only, never in the image); Nextcloud by hand (`docs/demo/m10.md`).

The server's first writable calendar of events is used; each test writes only
resources named by a fresh id and removes them. The server's host is allowed for the
test (`HERD_CALENDAR_ALLOWED_HOSTS`), so a server on `localhost` over plain http is
reached as an operator would list it."""

import base64
import os
import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from urllib.parse import urlsplit

import pytest

from app.core.config import get_settings
from app.modules.calendars.sync.caldav import hrefs, resources
from app.modules.calendars.sync.caldav.client import DavClient
from app.modules.calendars.sync.caldav.discovery import find_origin
from app.modules.calendars.sync.caldav.provider import CalDavProvider, basic
from app.modules.calendars.sync.provider import Access, LinkState, OutItem, RemoteItem
from tests.factories_calendar_sync import draft
from tests.test_caldav_resources import series_with_an_exception

URL = os.environ.get("HERD_TEST_CALDAV_URL", "")
USER = os.environ.get("HERD_TEST_CALDAV_USER", "")
PASSWORD = os.environ.get("HERD_TEST_CALDAV_PASSWORD", "")
NOW = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not (URL and USER and PASSWORD), reason="no CalDAV server (HERD_TEST_CALDAV_*)"
)


@dataclass
class Server:
    provider: CalDavProvider
    access: Access
    calendar: str

    def link(self, token: str | None) -> LinkState:
        return LinkState(self.calendar, token, "Europe/Berlin")

    async def read(self, token: str | None) -> tuple[dict[str, RemoteItem], str | None]:
        """Every page from `token` on: the items by remote id and the next token."""
        items: dict[str, RemoteItem] = {}
        page = None
        while True:
            changes = await self.provider.changes(self.access, self.link(token), page)
            items.update((i.remote_id, i) for i in changes.items)
            if changes.next_page is None:
                return items, changes.next_token
            page = changes.next_page


@pytest.fixture
async def server(monkeypatch: pytest.MonkeyPatch) -> Server:
    monkeypatch.setattr(get_settings(), "calendar_allowed_hosts", urlsplit(URL).hostname or "")
    found = await find_origin(URL)
    secret = base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
    access = Access({"Authorization": secret}, (found.origin,))
    provider = CalDavProvider()
    await provider.verify(access)  # sync-collection offered, no home elsewhere
    writable = [c for c in await provider.calendars(access) if c.writable]
    assert writable, "the server's account needs one writable calendar of events"
    return Server(provider, access, writable[0].remote_id)


def title(item: RemoteItem) -> str | None:
    return item.draft.content.title if item.draft is not None else None


def ours() -> str:
    return uuid.uuid4().hex + "0"  # an event id and its generation, as the engine forms


async def test_against_a_real_server_create_change_delete(server: Server) -> None:
    _, token = await server.read(None)
    name, uid = ours(), f"{uuid.uuid4()}@herd.test"
    made = await server.provider.put(
        server.access, server.link(token), OutItem(name, draft("Neu", uid=uid)), etag=None
    )
    assert made.remote_id == name and made.etag
    seen, token = await server.read(token)
    assert title(seen[name]) == "Neu"
    changed = await server.provider.put(
        server.access,
        server.link(token),
        OutItem(name, draft("Geändert", uid=uid)),
        etag=seen[name].etag,
    )
    assert changed.etag and changed.etag != made.etag
    seen, token = await server.read(token)
    assert title(seen[name]) == "Geändert"
    await server.provider.delete(server.access, server.link(token), name, etag=seen[name].etag)
    seen, _ = await server.read(token)
    assert seen[name].deleted


async def test_against_a_real_server_a_series_is_one_resource_both_ways(server: Server) -> None:
    _, token = await server.read(None)
    name = ours()
    sent = replace(series_with_an_exception(), uid=f"{uuid.uuid4()}@herd.test")
    await server.provider.put(server.access, server.link(token), OutItem(name, sent), etag=None)
    seen, token = await server.read(token)
    read = seen[name].draft
    assert read is not None and read.series.rrule == "FREQ=WEEKLY;COUNT=4"
    assert [o.content.title for o in read.overrides] == ["Verschoben"]
    await server.provider.delete(server.access, server.link(token), name, etag=seen[name].etag)


async def test_against_a_real_server_reads_what_another_client_wrote(server: Server) -> None:
    _, token = await server.read(None)
    name = f"elsewhere-{uuid.uuid4().hex}"
    body = resources.to_ics(draft("Von dort", uid=f"{uuid.uuid4()}@other.test"), now=NOW)
    client = DavClient(frozenset(server.access.origins), basic(server.access), get_settings())
    answer = await client.request(
        "PUT",
        server.calendar + hrefs.file_name(name),
        body=body,
        headers={"Content-Type": resources.MEDIA_TYPE, "If-None-Match": "*"},
    )
    assert answer.status in (201, 204), answer.status
    seen, token = await server.read(token)
    assert title(seen[name]) == "Von dort"
    await server.provider.delete(server.access, server.link(token), name, etag=seen[name].etag)
    seen, _ = await server.read(token)
    assert seen[name].deleted
