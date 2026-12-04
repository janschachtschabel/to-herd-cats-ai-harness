"""The CalDAV provider against the stub (plan M10 task 15, decisions 13, 14 and 19):
`sync-collection` with tokens and 507, `calendar-multiget`, PUT and DELETE with ETags,
the file name made of our event id, hrefs judged by their origin."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from app.modules.calendars.sync.caldav import resources, writes
from app.modules.calendars.sync.caldav.provider import CalDavProvider
from app.modules.calendars.sync.provider import (
    Access,
    LinkState,
    NotAuthorized,
    OutItem,
    PreconditionFailed,
    Refused,
    TokenExpired,
    Unavailable,
)
from tests.factories_calendar_sync import draft
from tests.support.caldav_stub import WORK, CalDavStub

NOW = datetime(2026, 11, 20, 8, 0, tzinfo=UTC)
OURS = "0192f3a4b5c6d7e8f90a1b2c3d4e5f600"


def access(stub: CalDavStub) -> Access:
    return Access({"Authorization": stub.state.authorization}, (stub.state.origin,))


def link(stub: CalDavStub, token: str | None = None) -> LinkState:
    return LinkState(stub.state.url(WORK), token, "Europe/Berlin")


def body(title: str, uid: str | None = None) -> bytes:
    return resources.to_ics(draft(title, uid=uid or f"{title}@remote.example.com"), now=NOW)


async def read_all(provider: CalDavProvider, stub: CalDavStub, token: str | None) -> tuple:
    items, page, pages = [], None, 0
    while True:
        changes = await provider.changes(access(stub), link(stub, token), page)
        items += changes.items
        pages += 1
        if changes.next_page is None:
            return items, changes.next_token, pages
        page = changes.next_page


async def test_sync_collection_reads_changes_and_deletions(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    state.put("a.ics", body("Eins"))
    state.put("b.ics", body("Zwei"))
    items, token, _ = await read_all(provider, caldav_egress, None)
    assert sorted((i.remote_id, i.draft.content.title) for i in items) == [  # type: ignore[union-attr]
        ("a", "Eins"),
        ("b", "Zwei"),
    ]
    assert all(i.etag and not i.deleted and i.organiser_is_self for i in items)
    state.put("a.ics", body("Eins, neu"))
    state.remove("b.ics")
    changed, again, _ = await read_all(provider, caldav_egress, token)
    by_id = {i.remote_id: i for i in changed}
    assert by_id["a"].draft.content.title == "Eins, neu"  # type: ignore[union-attr]
    assert by_id["b"].deleted and by_id["b"].draft is None
    assert again != token
    assert all("authorization" in r.headers for r in state.requests())


@pytest.mark.parametrize("status", [403, 409])
async def test_an_invalid_sync_token_starts_a_full_read(
    caldav_egress: CalDavStub, status: int
) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    state.switches.invalid_token_status = status
    state.put("a.ics", body("Eins"))
    _, token, _ = await read_all(provider, caldav_egress, None)
    state.expire_tokens()
    with pytest.raises(TokenExpired):
        await provider.changes(access(caldav_egress), link(caldav_egress, token), None)


async def test_a_truncated_report_is_read_in_further_pages(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    state.switches.truncates_report = 2
    for n in range(5):
        state.put(f"e{n}.ics", body(f"T{n}"))
    items, token, pages = await read_all(provider, caldav_egress, None)
    assert sorted(i.remote_id for i in items) == [f"e{n}" for n in range(5)]
    assert pages == 3 and token is not None
    state.put("e9.ics", body("T9"))
    later, _, _ = await read_all(provider, caldav_egress, token)
    assert [i.remote_id for i in later] == ["e9"]


async def test_a_large_report_is_cut_into_pages(caldav_egress: CalDavStub, monkeypatch) -> None:
    from app.modules.calendars.sync.caldav import changes as changes_module

    monkeypatch.setattr(changes_module, "PAGE_SIZE", 2)
    state, provider = caldav_egress.state, CalDavProvider()
    for n in range(5):
        state.put(f"e{n}.ics", body(f"T{n}"))
    items, token, pages = await read_all(provider, caldav_egress, None)
    assert sorted(i.remote_id for i in items) == [f"e{n}" for n in range(5)] and pages == 3
    state.put("e3.ics", body("T3, neu"))  # after the read began its token is held
    later, _, _ = await read_all(provider, caldav_egress, token)
    assert [i.remote_id for i in later] == ["e3"]


async def test_put_uses_if_match_and_if_none_match(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    item = OutItem(OURS, draft("Neu"))
    made = await provider.put(access(caldav_egress), link(caldav_egress), item, etag=None)
    [created] = state.requests("PUT")
    assert created.headers["if-none-match"] == "*" and "if-match" not in created.headers
    assert created.headers["content-type"].startswith("text/calendar")
    assert made.remote_id == OURS and made.etag == state.calendars[WORK].members[f"{OURS}.ics"].etag
    again = OutItem(OURS, draft("Geändert"))
    await provider.put(access(caldav_egress), link(caldav_egress), again, etag=made.etag)
    changed = state.requests("PUT")[-1]
    assert changed.headers["if-match"] == made.etag and "if-none-match" not in changed.headers


async def test_412_becomes_a_conflict(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    state.put(f"{OURS}.ics", body("Dort geändert"))
    with pytest.raises(PreconditionFailed):
        item = OutItem(OURS, draft("Hier"))
        await provider.put(access(caldav_egress), link(caldav_egress), item, etag='"alt"')
    with pytest.raises(PreconditionFailed):
        await provider.delete(access(caldav_egress), link(caldav_egress), OURS, etag='"alt"')


async def test_a_lost_worker_never_creates_twice(caldav_egress: CalDavStub) -> None:
    """The first create's answer was lost: the second meets its own object (412 on
    `If-None-Match: *`), reads its ETag and writes over it; one object stays."""
    state, provider = caldav_egress.state, CalDavProvider()
    item = OutItem(OURS, draft("Neu", uid="u-1"))
    await provider.put(access(caldav_egress), link(caldav_egress), item, etag=None)
    second = await provider.put(
        access(caldav_egress),
        link(caldav_egress),
        replace(item, draft=draft("Neuer", uid="u-1")),
        etag=None,
    )
    assert list(state.calendars[WORK].live()) == [f"{OURS}.ics"]
    assert second.etag == state.calendars[WORK].members[f"{OURS}.ics"].etag
    assert b"Neuer" in state.calendars[WORK].members[f"{OURS}.ics"].body


async def test_a_put_without_an_etag_is_followed_by_a_read(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    state.switches.put_without_etag = True
    stored = await provider.put(
        access(caldav_egress), link(caldav_egress), OutItem(OURS, draft("Neu")), etag=None
    )
    assert stored.etag == state.calendars[WORK].members[f"{OURS}.ics"].etag
    methods = [r.method for r in state.requests()]
    assert methods[methods.index("PUT") + 1 :] == ["PROPFIND"]


async def test_the_file_name_is_our_event_id_never_the_uid(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    item = OutItem(OURS, draft("Neu", uid="a/b c@x.example ../../etc"))
    await provider.put(access(caldav_egress), link(caldav_egress), item, etag=None)
    [put] = state.requests("PUT")
    assert put.path == f"{WORK}{OURS}.ics"
    assert list(state.calendars[WORK].live()) == [f"{OURS}.ics"]


async def test_a_uid_conflict_on_put_links_the_existing_resource(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    state.switches.no_uid_conflict = True
    state.put("theirs.ics", body("Dort", uid="same-uid"))
    stored = await provider.put(
        access(caldav_egress),
        link(caldav_egress),
        OutItem(OURS, draft("Hier", uid="same-uid")),
        etag=None,
    )
    assert stored.remote_id == "theirs"
    assert list(state.calendars[WORK].live()) == ["theirs.ics"]
    assert stored.etag == state.calendars[WORK].members["theirs.ics"].etag
    assert b"Hier" in state.calendars[WORK].members["theirs.ics"].body


async def test_a_copy_never_takes_over_the_member_holding_its_uid(
    caldav_egress: CalDavStub,
) -> None:
    """Task 16, review R16-6: that member is her own object; the copy is refused."""
    state, provider = caldav_egress.state, CalDavProvider()
    state.switches.no_uid_conflict = True
    state.put("theirs.ics", body("Dort", uid="same-uid"))
    before = state.calendars[WORK].members["theirs.ics"].body
    with pytest.raises(Refused) as refused:
        await provider.put(
            access(caldav_egress),
            link(caldav_egress),
            OutItem(OURS, draft("Hier", uid="same-uid"), copy=True),
            etag=None,
        )
    assert refused.value.code == writes.UID_TAKEN
    assert list(state.calendars[WORK].live()) == ["theirs.ics"]
    assert state.calendars[WORK].members["theirs.ics"].body == before


async def test_hrefs_outside_the_origins_are_ignored_and_counted(
    caldav_egress: CalDavStub,
) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    state.switches.href_on_another_host = True
    state.put("a.ics", body("Eins"))
    changes = await provider.changes(access(caldav_egress), link(caldav_egress), None)
    assert [i.remote_id for i in changes.items] == ["a"]
    assert changes.counts["href_on_another_host"] == 1
    assert "other.test" not in {r.host for r in state.requests()}


async def test_differently_encoded_hrefs_match_one_resource(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    state.switches.odd_hrefs = True
    state.put("an~na-1.ics", body("Eins"))
    items, token, _ = await read_all(provider, caldav_egress, None)
    assert [i.remote_id for i in items] == ["an~na-1"]
    state.remove("an~na-1.ics")
    gone, _, _ = await read_all(provider, caldav_egress, token)
    assert [(i.remote_id, i.deleted) for i in gone] == [("an~na-1", True)]
    await provider.delete(access(caldav_egress), link(caldav_egress), "an~na-1", etag=None)


async def test_a_calendar_off_the_confirmed_origins_is_never_asked(
    caldav_egress: CalDavStub,
) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    elsewhere = LinkState(state.url(WORK, "other.test"), None, "UTC")
    with pytest.raises(Unavailable) as refused:
        await provider.changes(access(caldav_egress), elsewhere, None)
    assert refused.value.code == "calendar_sync.href_outside"
    assert state.requests() == []


async def test_a_refused_password_is_not_authorised(caldav_egress: CalDavStub) -> None:
    provider = CalDavProvider()
    wrong = Access({"Authorization": "d3Jvbmc6d3Jvbmc="}, (caldav_egress.state.origin,))
    with pytest.raises(NotAuthorized):
        await provider.changes(wrong, link(caldav_egress), None)
    blank = Access({}, (caldav_egress.state.origin,))
    with pytest.raises(NotAuthorized):
        await provider.calendars(blank)


async def test_deleting_a_gone_resource_is_no_failure(caldav_egress: CalDavStub) -> None:
    state, provider = caldav_egress.state, CalDavProvider()
    etag = state.put(f"{OURS}.ics", body("Weg"))
    await provider.delete(access(caldav_egress), link(caldav_egress), OURS, etag=etag)
    [deleted] = state.requests("DELETE")
    assert deleted.headers["if-match"] == etag
    await provider.delete(access(caldav_egress), link(caldav_egress), OURS, etag=None)
    assert not state.calendars[WORK].live()


async def test_every_request_carries_exactly_basic_and_the_stored_secret_to_confirmed_origins(
    caldav_egress: CalDavStub,
) -> None:
    """The connector stores `base64(user:password)` (task 13c); the provider sends it as
    `Authorization: Basic <secret>` and nowhere but the confirmed origins."""
    state, provider = caldav_egress.state, CalDavProvider()
    state.switches.home_host = "home.test"
    home = f"https://home.test:{state.port}"
    both = Access({"Authorization": state.authorization}, (state.origin, home))
    [calendar] = await provider.calendars(both)
    on_home = LinkState(calendar.remote_id, None, "UTC")
    await provider.put(both, on_home, OutItem(OURS, draft("Neu")), etag=None)
    await provider.changes(both, on_home, None)
    sent = state.requests()
    assert sent and {r.headers.get("authorization") for r in sent} == {
        f"Basic {state.authorization}"
    }
    assert {r.host for r in sent} == {"dav.test", "home.test"}
    state.log.clear()
    only_dav = Access({"Authorization": state.authorization}, (state.origin,))
    with pytest.raises(Unavailable):
        await provider.changes(only_dav, on_home, None)
    assert await provider.calendars(only_dav) == []
    assert {r.host for r in state.requests()} == {"dav.test"}
