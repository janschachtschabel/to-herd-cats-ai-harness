"""What a person's linked calendars may cost (review R13c-3 and R13c-4, rulings on task
13c): at most 5 accounts per person, and asking a provider from a request (the remote
calendars, linking, a mode change to `two_way`) 30 times in 10 minutes per person."""

from app.modules.calendars.sync.accounts import MAX_ACCOUNTS
from app.modules.calendars.sync.remote_limit import REMOTE_LIMIT
from tests.factories_calendar_accounts import ACCOUNTS, LINKS, Syncing, connect, link, syncing
from tests.test_hostile_cursors import HOSTILE

__all__ = ["syncing"]


async def test_a_person_holds_at_most_five_accounts(syncing: Syncing) -> None:
    for n in range(MAX_ACCOUNTS):
        await connect(syncing.client, f"https://dav{n}.example.com")
    body = {
        "provider": "caldav",
        "origins": ["https://dav9.example.com"],
        "username": "anna",
        "password": "x",
    }
    refused = await syncing.client.post(ACCOUNTS, json=body)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        409,
        "calendar_sync.account_limit",
    )
    await connect(syncing.admin_client)  # hers alone are counted
    listed = await syncing.client.get(ACCOUNTS)
    gone = await syncing.client.delete(f"{ACCOUNTS}/{listed.json()['items'][0]['id']}")
    assert gone.status_code == 204, gone.text
    await connect(syncing.client, "https://dav9.example.com")


async def test_asking_the_provider_is_limited_per_person(syncing: Syncing) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-a", "read_only")  # asks once
    remote = f"{ACCOUNTS}/{made['id']}/remote-calendars"
    for _ in range(REMOTE_LIMIT - 1):
        r = await syncing.client.get(remote)
        assert r.status_code == 200, r.text
    asked = len([c for c in syncing.fake.calls if c == "calendars"])
    refused = await syncing.client.get(remote)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        429,
        "calendar_sync.remote_limited",
    )
    assert int(refused.headers["Retry-After"]) >= 1
    to_two_way = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "two_way", "version": linked["version"]}
    )
    assert (to_two_way.status_code, to_two_way.json()["error"]["code"]) == (
        429,
        "calendar_sync.remote_limited",
    )
    assert len([c for c in syncing.fake.calls if c == "calendars"]) == asked  # none sent
    other = await connect(syncing.admin_client)
    theirs = await syncing.admin_client.get(f"{ACCOUNTS}/{other['id']}/remote-calendars")
    assert theirs.status_code == 200, theirs.text  # her limit is hers
    mode = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "busy_only", "version": linked["version"]}
    )
    assert mode.status_code == 200, mode.text  # a mode that asks nothing passes


async def test_a_hostile_cursor_spends_none_of_her_asks(syncing: Syncing) -> None:
    """The remote calendars' cursor is judged before the provider is asked or the ask
    counted: a cursor it cannot use is 422 and leaves all 30 asks to her."""
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    remote = f"{ACCOUNTS}/{made['id']}/remote-calendars"
    hostile = [cursor for name, cursor in sorted(HOSTILE.items()) if name != "empty"]
    for cursor in hostile + hostile:  # more than her 30 asks
        r = await syncing.client.get(remote, params={"cursor": cursor})
        assert (r.status_code, r.json()["error"]["code"]) == (422, "validation_failed")
    assert "calendars" not in syncing.fake.calls
    for _ in range(REMOTE_LIMIT):
        r = await syncing.client.get(remote)
        assert r.status_code == 200, r.text
