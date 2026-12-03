"""Finding a CalDAV server and its calendars (plan M10 task 15, RFC 6764, decision 18,
I14): the well-known redirects without credentials, the person's access only to the
origins she confirmed, a calendar home on another host named and not asked."""

import pytest

from app.modules.calendars.sync.caldav import discovery
from app.modules.calendars.sync.caldav.discovery import DiscoveryFailed
from tests.support.caldav_stub import HOME, WORK, CalDavStub


def basic(stub: CalDavStub) -> dict[str, str]:
    return {"Authorization": f"Basic {stub.state.authorization}"}


def authorised_hosts(stub: CalDavStub) -> set[str]:
    return {r.host for r in stub.state.requests() if "authorization" in r.headers}


async def test_discovery_follows_well_known_without_credentials(
    caldav_egress: CalDavStub,
) -> None:
    stub = caldav_egress
    found = await discovery.find_origin(stub.state.url("/"))
    assert (found.origin, found.redirects) == (stub.state.origin, 1)
    assert stub.state.requests() and authorised_hosts(stub) == set()
    [asked] = [r for r in stub.state.requests() if r.path == "/.well-known/caldav"]
    assert asked.method == "PROPFIND"
    assert asked.headers["user-agent"].startswith("to-herd-cats-ai/")
    seen = await discovery.find_calendars(
        found.origin, basic(stub), confirmed=frozenset({found.origin})
    )
    [work] = seen.calendars
    assert work.remote_id == stub.state.url(WORK) and work.name == "Arbeit"
    assert work.writable and work.time_zone == "Europe/Berlin"  # tasks and inbox left out
    assert seen.sync_collection and seen.other_hosts == set()
    assert seen.addresses == {"anna@example.com"}
    assert authorised_hosts(stub) == {"dav.test"}


async def test_a_server_without_the_well_known_address_is_its_given_origin(
    caldav_egress: CalDavStub,
) -> None:
    caldav_egress.state.redirects.clear()
    found = await discovery.find_origin(caldav_egress.state.url("/dav/"))
    assert (found.origin, found.redirects) == (caldav_egress.state.origin, 0)


async def test_discovery_refuses_a_redirect_to_a_private_address(
    caldav_egress: CalDavStub,
) -> None:
    state = caldav_egress.state
    state.redirects[("dav.test", "/.well-known/caldav")] = state.url("/dav/", "private.test")
    with pytest.raises(DiscoveryFailed) as refused:
        await discovery.find_origin(state.url("/"))
    assert refused.value.code == "calendar_sync.redirect_blocked"
    assert {r.host for r in state.requests()} == {"dav.test"}


async def test_discovery_follows_at_most_three_redirects(caldav_egress: CalDavStub) -> None:
    state = caldav_egress.state
    state.redirects = {
        ("dav.test", "/.well-known/caldav"): "/a",
        ("dav.test", "/a"): "/b",
        ("dav.test", "/b"): "/c",
        ("dav.test", "/c"): "/d",
    }
    with pytest.raises(DiscoveryFailed) as refused:
        await discovery.find_origin(state.url("/"))
    assert refused.value.code == "calendar_sync.too_many_redirects"


async def test_a_home_set_on_another_host_needs_confirmation(caldav_egress: CalDavStub) -> None:
    """iCloud's form: `caldav.icloud.com` names a home on `pNN-caldav.icloud.com`."""
    state = caldav_egress.state
    state.switches.home_host = "home.test"
    home = f"https://home.test:{state.port}"
    unconfirmed = await discovery.find_calendars(
        state.origin, basic(caldav_egress), confirmed=frozenset({state.origin})
    )
    assert unconfirmed.other_hosts == {home} and unconfirmed.calendars == []
    assert "home.test" not in {r.host for r in state.requests()}
    confirmed = await discovery.find_calendars(
        state.origin, basic(caldav_egress), confirmed=frozenset({state.origin, home})
    )
    assert [c.remote_id for c in confirmed.calendars] == [state.url(WORK, "home.test")]
    assert confirmed.other_hosts == set()


async def test_basic_credentials_go_only_to_confirmed_origins(caldav_egress: CalDavStub) -> None:
    state = caldav_egress.state
    state.switches.home_host = "home.test"
    state.redirects[("dav.test", "/.well-known/caldav")] = state.url("/dav/", "other.test")
    seen = await discovery.find_calendars(
        state.origin, basic(caldav_egress), confirmed=frozenset({state.origin})
    )
    assert seen.calendars == []
    assert authorised_hosts(caldav_egress) == {"dav.test"}
    assert all(r.host != "home.test" for r in state.requests())
    asked_other = [r for r in state.requests() if r.host == "other.test"]
    assert asked_other == []  # a redirect off the confirmed origins is not followed


async def test_a_server_without_sync_collection_is_named(caldav_egress: CalDavStub) -> None:
    state = caldav_egress.state
    for calendar in state.calendars.values():
        calendar.sync = False
    seen = await discovery.find_calendars(
        state.origin, basic(caldav_egress), confirmed=frozenset({state.origin})
    )
    assert not seen.sync_collection and seen.calendars == []


async def test_a_refused_access_is_not_authorised(caldav_egress: CalDavStub) -> None:
    from app.modules.calendars.sync.provider import NotAuthorized

    state = caldav_egress.state
    with pytest.raises(NotAuthorized):
        await discovery.find_calendars(
            state.origin,
            {"Authorization": "Basic d3Jvbmc6d3Jvbmc="},
            confirmed=frozenset({state.origin}),
        )
    assert HOME not in {r.path for r in state.requests()}
