"""A person's linked calendars through the API (plan M10 decisions 12, 13 and 18, task
13c): connecting an account (`calendar.sync`), its remote calendars, linking one into
an `external` calendar of her personal space, sync now, and that every account and
link is hers alone (anyone else, admins included: 404 as for an unknown id)."""

import base64
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.calendars.models import Calendar, CalendarKind
from app.modules.calendars.sync.models import AccountState, CalendarAccount, CalendarLink
from app.modules.connectors.models import Connector
from app.modules.spaces.models import Space, SpaceKind
from tests.factories import MakeUser
from tests.factories_calendar import logged_in
from tests.factories_calendar_accounts import (
    ACCOUNTS,
    LINKS,
    ORIGIN,
    PASSWORD,
    Syncing,
    connect,
    link,
    syncing,
)
from tests.factories_purposes import sync_on

__all__ = ["syncing"]


async def test_connecting_needs_calendar_sync(
    syncing: Syncing, make_client: object, make_user: MakeUser, session: AsyncSession
) -> None:
    guest = await logged_in(make_client, await make_user(SystemRole.GUEST))
    body = {"provider": "caldav", "origins": [ORIGIN], "username": "a", "password": "b"}
    refused = await guest.post(ACCOUNTS, json=body)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    await sync_on(syncing.admin_client, False)
    off = await syncing.client.post(ACCOUNTS, json=body)
    assert (off.status_code, off.json()["error"]["code"]) == (403, "auth.permission_denied")
    await sync_on(syncing.admin_client)
    made = await connect(syncing.client)
    assert (made["provider"], made["state"], made["origins"]) == ("caldav", "active", [ORIGIN])
    assert (made["last_code"], made["version"]) == (None, 1)
    assert PASSWORD not in str(made)
    row = await session.get(CalendarAccount, uuid.UUID(made["id"]))
    assert row is not None and row.user_id == syncing.person.id
    connector = await session.get(Connector, row.connector_id)
    assert connector is not None and connector.purpose == "calendar"
    assert connector.secret_ref is not None and connector.secret_ref.startswith("enc:")
    assert connector.header_name == "Authorization"


async def test_a_connection_refuses_what_cannot_be_dialled(syncing: Syncing) -> None:
    def body(origins: list[str], username: str = "anna") -> dict[str, object]:
        return {"provider": "caldav", "origins": origins, "username": username, "password": "p"}

    for origins, code in (
        (["http://dav.example.com"], "calendar_sync.origin_not_https"),
        (["https://dav.example.com/dav/"], "connector.origin_invalid"),
        (["https://10.0.0.7"], "calendar_sync.origin_private"),
        (["https://localhost"], "calendar_sync.origin_private"),
    ):
        r = await syncing.client.post(ACCOUNTS, json=body(origins))
        assert (r.status_code, r.json()["error"]["code"]) == (422, code), origins
    r = await syncing.client.post(ACCOUNTS, json=body([ORIGIN], username="an:na"))
    assert (r.status_code, r.json()["error"]["code"]) == (422, "calendar_sync.username_invalid")
    r = await syncing.client.post(ACCOUNTS, json={"provider": "caldav", "origins": [ORIGIN]})
    assert r.status_code == 422


async def test_my_accounts_are_mine_alone(
    syncing: Syncing, make_client: object, make_user: MakeUser
) -> None:
    made = await connect(syncing.client)
    other = await logged_in(make_client, await make_user())
    for client in (other, syncing.admin_client):
        assert (await client.get(ACCOUNTS)).json()["items"] == []
        for method, path in (
            ("GET", f"{ACCOUNTS}/{made['id']}"),
            ("GET", f"{ACCOUNTS}/{made['id']}/links"),
            ("GET", f"{ACCOUNTS}/{made['id']}/remote-calendars"),
            ("POST", f"{ACCOUNTS}/{made['id']}/sync"),
            ("DELETE", f"{ACCOUNTS}/{made['id']}"),
        ):
            r = await client.request(method, path)
            assert r.status_code == 404, (method, path, r.text)
            assert r.json()["error"]["code"] == "calendar_sync.account_not_found"
    mine = (await syncing.client.get(ACCOUNTS)).json()["items"]
    assert [a["id"] for a in mine] == [made["id"]]


async def test_remote_calendars_come_from_the_provider_with_her_access(
    syncing: Syncing,
) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    syncing.fake.calendar("cal-b", "Feiertage", writable=False)
    made = await connect(syncing.client, ORIGIN, "https://p07-dav.example.com")
    first = await syncing.client.get(
        f"{ACCOUNTS}/{made['id']}/remote-calendars", params={"limit": 1}
    )
    assert first.status_code == 200, first.text
    [a] = first.json()["items"]
    assert (a["remote_id"], a["name"], a["writable"], a["link_id"]) == (
        "cal-a",
        "Arbeit",
        True,
        None,
    )
    rest = await syncing.client.get(
        f"{ACCOUNTS}/{made['id']}/remote-calendars",
        params={"limit": 1, "cursor": first.json()["next_cursor"]},
    )
    [b] = rest.json()["items"]
    assert (b["remote_id"], b["writable"], rest.json()["next_cursor"]) == ("cal-b", False, None)
    first_access, access = syncing.fake.accesses  # each page asks anew
    assert first_access == access
    expected = base64.b64encode(f"anna:{PASSWORD}".encode()).decode()
    assert dict(access.headers) == {"Authorization": expected}  # Basic is task 15's
    assert access.origins == (ORIGIN, "https://p07-dav.example.com")


async def test_a_provider_failure_answers_with_its_code(syncing: Syncing) -> None:
    from app.modules.calendars.sync.provider import Unavailable

    made = await connect(syncing.client)
    syncing.fake.fail("calendars", Unavailable("calendar_sync.http_503"))
    r = await syncing.client.get(f"{ACCOUNTS}/{made['id']}/remote-calendars")
    assert (r.status_code, r.json()["error"]["code"]) == (502, "calendar_sync.http_503")


async def test_linking_a_calendar_creates_an_external_calendar_in_my_personal_space(
    syncing: Syncing, session: AsyncSession
) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    syncing.fake.calendar("cal-b", "Feiertage", writable=False)
    made = await connect(syncing.client)
    later = datetime(2030, 1, 1, tzinfo=UTC)
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(made["id"]))
        .values(next_sync_at=later)
    )
    linked = await link(syncing.client, made["id"], "cal-a")
    assert (linked["remote_id"], linked["mode"], linked["state"], linked["version"]) == (
        "cal-a",
        "two_way",
        "ok",
        1,
    )
    assert linked["held_back"] == 0
    calendar = await session.get(Calendar, uuid.UUID(linked["calendar_id"]))
    assert calendar is not None and (calendar.kind, calendar.name) == (
        CalendarKind.EXTERNAL,
        "Arbeit",
    )
    space = await session.get(Space, calendar.space_id)
    assert space is not None and space.kind == SpaceKind.PERSONAL
    assert space.owner_user_id == syncing.person.id
    account = await session.get(CalendarAccount, uuid.UUID(made["id"]))
    assert account is not None
    await session.refresh(account)
    assert account.next_sync_at < later  # read at once
    read_only = await link(syncing.client, made["id"], "cal-b")
    assert read_only["mode"] == "read_only"  # the provider allows reading only
    again = await syncing.client.post(
        f"{ACCOUNTS}/{made['id']}/links", json={"remote_id": "cal-a", "mode": "two_way"}
    )
    assert (again.status_code, again.json()["error"]["code"]) == (
        409,
        "calendar_sync.already_linked",
    )
    unknown = await syncing.client.post(
        f"{ACCOUNTS}/{made['id']}/links", json={"remote_id": "cal-x", "mode": "two_way"}
    )
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (
        404,
        "calendar_sync.remote_not_found",
    )
    listed = (await syncing.client.get(f"{ACCOUNTS}/{made['id']}/links")).json()["items"]
    assert {i["id"] for i in listed} == {linked["id"], read_only["id"]}
    remote = (await syncing.client.get(f"{ACCOUNTS}/{made['id']}/remote-calendars")).json()
    assert {r["remote_id"]: r["link_id"] for r in remote["items"]} == {
        "cal-a": linked["id"],
        "cal-b": read_only["id"],
    }


async def test_setting_a_mode_with_a_stale_version_answers_409(syncing: Syncing) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-a")
    changed = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "read_only", "version": 1}
    )
    assert changed.status_code == 200, changed.text
    assert (changed.json()["mode"], changed.json()["version"]) == ("read_only", 2)
    stale = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "two_way", "version": 1}
    )
    assert (stale.status_code, stale.json()["error"]["code"]) == (
        409,
        "calendar_sync.link_version_conflict",
    )
    back = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "two_way", "version": 2}
    )
    assert back.json()["mode"] == "two_way"


async def test_a_read_only_remote_calendar_never_turns_two_way(syncing: Syncing) -> None:
    syncing.fake.calendar("cal-b", "Feiertage", writable=False)
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-b", mode="busy_only")
    r = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "two_way", "version": linked["version"]}
    )
    assert (r.status_code, r.json()["error"]["code"]) == (409, "calendar_sync.remote_read_only")


async def test_a_mode_to_or_from_busy_only_reads_the_calendar_anew(
    syncing: Syncing, session: AsyncSession
) -> None:
    from tests.factories_calendar import new_event

    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-a")
    await new_event(syncing.client, linked["calendar_id"], title="Geheim")
    await session.execute(
        update(CalendarLink)
        .where(CalendarLink.id == uuid.UUID(linked["id"]))
        .values(sync_token="t9", sync_page="2")
    )
    r = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "busy_only", "version": 1}
    )
    assert r.status_code == 200, r.text
    row = await session.get(CalendarLink, uuid.UUID(linked["id"]))
    assert row is not None
    await session.refresh(row)
    assert (row.sync_token, row.sync_page) == (None, None)
    from app.modules.calendars.event_models import CalendarEvent

    left = await session.scalars(
        select(CalendarEvent.title).where(
            CalendarEvent.calendar_id == uuid.UUID(linked["calendar_id"])
        )
    )
    assert left.all() == []  # its content gone; the next read stores times alone


async def test_sync_now_brings_a_syncing_account_forward(
    syncing: Syncing, session: AsyncSession
) -> None:
    made = await connect(syncing.client)
    account_id = uuid.UUID(made["id"])
    later = datetime.now(UTC) + timedelta(hours=3)
    await session.execute(
        update(CalendarAccount).where(CalendarAccount.id == account_id).values(next_sync_at=later)
    )
    r = await syncing.client.post(f"{ACCOUNTS}/{made['id']}/sync")
    assert r.status_code == 202, r.text
    row = await session.get(CalendarAccount, account_id)
    assert row is not None
    await session.refresh(row)
    assert row.next_sync_at < later
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == account_id)
        .values(state=AccountState.NEEDS_RECONNECT)
    )
    refused = await syncing.client.post(f"{ACCOUNTS}/{made['id']}/sync")
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        409,
        "calendar_sync.not_syncing",
    )


async def test_a_new_password_resumes_a_refused_account(
    syncing: Syncing, session: AsyncSession
) -> None:
    made = await connect(syncing.client)
    account_id = uuid.UUID(made["id"])
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == account_id)
        .values(state=AccountState.NEEDS_RECONNECT, last_code="calendar_sync.not_authorized")
    )
    row = await session.get(CalendarAccount, account_id)
    assert row is not None
    before = (await session.get(Connector, row.connector_id)).secret_ref  # type: ignore[union-attr]
    r = await syncing.client.put(
        f"{ACCOUNTS}/{made['id']}/access",
        json={"username": "anna", "password": "neu-456", "version": 1},
    )
    assert r.status_code == 200, r.text
    assert (r.json()["state"], r.json()["last_code"], r.json()["version"]) == ("active", None, 2)
    connector = await session.get(Connector, row.connector_id)
    assert connector is not None and connector.secret_ref != before
    stale = await syncing.client.put(
        f"{ACCOUNTS}/{made['id']}/access",
        json={"username": "anna", "password": "x", "version": 1},
    )
    assert (stale.status_code, stale.json()["error"]["code"]) == (
        409,
        "calendar_sync.account_version_conflict",
    )
