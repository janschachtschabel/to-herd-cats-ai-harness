"""The fix wave of the review of M10 task 15 (rulings-15.md) beyond its proofs
(`test_review_task15.py`): one budget for a page's parse, a page that cannot be read
in the child counts as unreadable, a conditional write answered 404/410, a listing over
the byte cap, the remote limit and the account limit around `verify`."""

import subprocess
import sys
import uuid
from pathlib import Path
from types import FrameType

import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import get_settings
from app.modules.calendars import ical_bounded
from app.modules.calendars.ical import pages
from app.modules.calendars.sync import providers, pull, remote_limit
from app.modules.calendars.sync.caldav import changes, client, writes
from app.modules.calendars.sync.caldav.client import Answer
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.models import CalendarLink, LinkStatus
from app.modules.calendars.sync.provider import (
    LinkState,
    OutItem,
    PreconditionFailed,
    Unavailable,
)
from app.modules.calendars.sync.repository import SyncRepository
from tests.factories_calendar_accounts import ACCOUNTS, Syncing, syncing
from tests.factories_calendar_sync import clock, draft, fake
from tests.real_db import RealDb
from tests.support import ical_hostile_caps
from tests.support.caldav_stub import CalDavStub
from tests.support.clock import SettableClock
from tests.test_caldav_sync import NOW, at_stub, round_
from tests.test_review_task15 import (
    EVENT,
    MAX_CALLS,
    ORIGIN,
    Server,
    listed,
    multistatus,
    read,
    with_data,
)

__all__ = ["clock", "fake", "syncing"]  # fixtures

DISCOVERY = f"{ACCOUNTS}/caldav/discovery"


def test_one_page_is_parsed_under_one_budget() -> None:
    """R15-1: 100 bodies each built to spend a whole parse budget cost no more than
    one file: the page shares one `Budget` (`ical.pages.parse_many`)."""
    hostile = ical_hostile_caps.SHAPES["sparse_counted_rules_with_a_far_occurrence"](2000)
    calls = 0

    def note(frame: FrameType, event: str, arg: object) -> None:
        nonlocal calls
        if event == "call":
            calls += 1
            if calls > MAX_CALLS:
                raise OverflowError("more work than one file may cost")

    sys.setprofile(note)
    try:
        parsed = pages.parse_many([hostile] * 100, default_zone="Europe/Berlin", limit=1)
    finally:
        sys.setprofile(None)
    assert len(parsed) == 100 and calls <= MAX_CALLS


def test_bodies_travel_framed_both_ways() -> None:
    bodies = [b"", b"a\x00b", EVENT % b"x"]
    assert pages.unframe(pages.frame(bodies)) == bodies
    with pytest.raises(ValueError):
        pages.unframe(pages.frame(bodies)[:-1])


def test_the_page_child_imports_the_reader_alone() -> None:
    """Nit: the child that reads a page under its limits imports nothing of the app but
    the reader (no settings, no database, no sync code), as `ical_child` does."""
    probe = (
        "import sys, app.modules.calendars.ical_page_child;"
        "print('\\n'.join(m for m in sys.modules if m.startswith('app')))"
    )
    found = subprocess.run(
        [sys.executable, "-E", "-s", "-c", probe],
        cwd=Path(ical_bounded.__file__).resolve().parents[3],
        capture_output=True,
        check=True,
        text=True,
    ).stdout.split()
    outside = [m for m in found if m not in {"app", "app.modules"}]
    assert all(m.startswith("app.modules.calendars") for m in outside), outside
    assert not [m for m in outside if ".sync" in m or m.endswith("ical_bounded")], outside


async def test_a_page_the_child_refuses_is_unreadable_never_deleted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R15-1: a page whose parse the child gives up on (CPU time, memory) counts its
    members as unreadable; none is taken as deleted."""

    async def refused(*args: object, **kwargs: object) -> object:
        raise ical_bounded.too_costly()

    monkeypatch.setattr(ical_bounded, "parse_many_bounded", refused)
    server = Server(
        multistatus([listed("a.ics"), listed("b.ics")], "t1"),
        multistatus([with_data("a.ics", EVENT % b"a"), with_data("b.ics", EVENT % b"b")]),
    )
    found = await read(server)
    assert [(i.remote_id, i.draft, i.deleted) for i in found.items] == [
        ("a", None, False),
        ("b", None, False),
    ]
    assert found.counts[changes.PAGE_UNREADABLE] == 2


async def test_a_page_reads_through_the_child() -> None:
    server = Server(
        multistatus([listed("a.ics"), listed("gone.ics")], "t1"),
        multistatus(
            [
                with_data("a.ics", EVENT % b"a"),
                "<d:response><d:href>/cal/work/gone.ics</d:href>"
                "<d:status>HTTP/1.1 410 Gone</d:status></d:response>",
            ]
        ),
    )
    found = await read(server)
    by_id = {i.remote_id: i for i in found.items}
    assert by_id["a"].draft is not None and by_id["a"].draft.uid == "a"
    assert by_id["gone"].deleted


async def test_a_multiget_answer_over_the_cap_leaves_the_members_unread() -> None:
    class Big(Server):
        async def request(self, method: str, url: str, *, body: bytes = b"", **_: object) -> Answer:
            if b"calendar-multiget" in body:
                raise Unavailable("calendar_sync.too_large")
            return await super().request(method, url, body=body)

    found = await read(Big(multistatus([listed("a.ics")], "t1")))
    [item] = found.items
    assert (item.draft, item.deleted) == (None, False)
    assert found.counts[changes.MEMBER_UNREADABLE] == 1


class Refusing:
    """A server answering every request with one status."""

    def __init__(self, status: int) -> None:
        self.origins = frozenset({ORIGIN})
        self.status = status

    async def request(self, method: str, url: str, **_: object) -> Answer:
        return Answer(self.status, b"", url, None, None, None)


LINK = LinkState(ORIGIN + "/cal/work/", None, "Europe/Berlin")


@pytest.mark.parametrize("status", [404, 410])
async def test_a_conditional_write_answered_gone_is_a_refused_precondition(status: int) -> None:
    """R15-10: the member went meanwhile; the round must not fail for good."""
    item = OutItem("0" * 33, draft("x"))
    with pytest.raises(PreconditionFailed):
        await writes.put(Refusing(status), LINK, item, etag='"1"', now=NOW)  # type: ignore[arg-type]
    with pytest.raises(PreconditionFailed):
        await writes.delete(Refusing(status), LINK, "0" * 33, etag='"1"')  # type: ignore[arg-type]
    await writes.delete(Refusing(status), LINK, "0" * 33, etag=None)  # type: ignore[arg-type]


async def test_a_listing_over_the_cap_makes_the_link_too_large(
    real_db: RealDb,
    fake: object,
    caldav_egress: CalDavStub,
    clock: SettableClock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R15-11: a calendar whose listing passes the byte cap turns the link `too_large`
    (the engine's state), and the round is not failed."""
    from app.modules.calendars.sync.caldav import resources

    for n in range(30):
        caldav_egress.state.put(f"e{n}.ics", resources.to_ics(draft(f"T{n}", uid=f"u{n}"), now=NOW))
    at = await at_stub(real_db, caldav_egress, clock)
    monkeypatch.setattr(client, "MAX_BYTES", 2000)
    result = await round_(real_db, at, clock)
    assert result.outcome == "synced", result
    assert result.counts[pull.LISTING_TOO_LARGE] == 1
    async with real_db.database.session_factory() as session:
        row = await session.scalar(select(CalendarLink).where(CalendarLink.id == at.link_id))
        assert row is not None and row.state == LinkStatus.TOO_LARGE
        assert await SyncRepository(session, real_db.org_id).link(at.link_id) is not None


@pytest.fixture
def served(syncing: Syncing, caldav_egress: CalDavStub, monkeypatch: pytest.MonkeyPatch) -> Syncing:
    monkeypatch.setitem(providers.PROVIDERS, "caldav", CalDavProvider())
    return syncing


def body(stub: CalDavStub) -> dict[str, object]:
    return {
        "provider": "caldav",
        "origins": [stub.state.origin],
        "username": stub.state.user,
        "password": stub.state.password,
    }


async def test_discovery_and_connecting_count_against_the_remote_limit(
    served: Syncing, caldav_egress: CalDavStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R15-8 (R13c-4): both ask a server from a request."""
    monkeypatch.setattr(remote_limit, "REMOTE_LIMIT", 2)
    found = await served.client.post(DISCOVERY, json={"url": caldav_egress.state.url("/")})
    assert found.status_code == 200, found.text
    made = await served.client.post(ACCOUNTS, json=body(caldav_egress))
    assert made.status_code == 201, made.text
    asked = len(caldav_egress.state.requests())
    for refused in (
        await served.client.post(DISCOVERY, json={"url": caldav_egress.state.url("/")}),
        await served.client.post(ACCOUNTS, json=body(caldav_egress)),
    ):
        assert (refused.status_code, refused.json()["error"]["code"]) == (
            429,
            "calendar_sync.remote_limited",
        )
    assert len(caldav_egress.state.requests()) == asked  # nothing sent


async def test_the_account_limit_is_judged_before_and_after_verify(
    served: Syncing, caldav_egress: CalDavStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R15-8 (R13c-3): at the limit nothing is asked; reached while the server was
    asked (another request), nothing is stored."""
    from app.modules.calendars.sync import accounts
    from app.modules.calendars.sync.account_repository import AccountRepository

    monkeypatch.setattr(accounts, "MAX_ACCOUNTS", 0)
    refused = await served.client.post(ACCOUNTS, json=body(caldav_egress))
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        409,
        "calendar_sync.account_limit",
    )
    assert caldav_egress.state.requests() == []

    monkeypatch.setattr(accounts, "MAX_ACCOUNTS", 1)
    counts = iter([0, 1])
    real = AccountRepository.count_own

    async def counting(self: AccountRepository, user_id: uuid.UUID) -> int:
        await real(self, user_id)
        return next(counts)

    monkeypatch.setattr(AccountRepository, "count_own", counting)
    late = await served.client.post(ACCOUNTS, json=body(caldav_egress))
    assert (late.status_code, late.json()["error"]["code"]) == (409, "calendar_sync.account_limit")
    assert caldav_egress.state.requests() != []  # it was asked, then refused
    assert (await served.client.get(ACCOUNTS)).json()["items"] == []


async def test_no_password_goes_out_without_the_secret_key(
    served: Syncing, caldav_egress: CalDavStub, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Nit: a password that could not be stored is not sent to the server first."""
    monkeypatch.setattr(get_settings(), "secret_key", None)
    refused = await served.client.post(ACCOUNTS, json=body(caldav_egress))
    assert refused.json()["error"]["code"] == "secrets.key_missing"
    assert caldav_egress.state.requests() == []


async def test_other_hosts_are_named_at_most_three(caldav_egress: CalDavStub) -> None:
    """Nit: `details.hosts` holds at most as many origins as an account may confirm."""
    from app.modules.calendars.sync import caldav_connect
    from app.modules.calendars.sync.provider import OtherHosts

    class Many(CalDavProvider):
        async def verify(self, access: object) -> None:  # type: ignore[override]
            raise OtherHosts([f"https://h{n}.example.com" for n in range(10)])

    with pytest.raises(Exception) as found:
        await caldav_connect.verify(Many(), [ORIGIN], SecretStr("eDp5"), None)
    assert len(found.value.details["hosts"]) == 3  # type: ignore[attr-defined]
