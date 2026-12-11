"""A person's own time zone (plan M10 decision 9): `app_user.time_zone`, an IANA name or
empty, set in `PATCH /api/auth/me` and read back by `/auth/me` (the calendar's working
hours and all-day busy times read it, `calendars/freebusy.py`)."""

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.users.models import User

ME = "/api/auth/me"


async def _version(client: AsyncClient) -> int:
    version: int = (await client.get(ME)).json()["user"]["version"]
    return version


async def test_a_person_sets_and_clears_her_time_zone(guest_client: AsyncClient) -> None:
    me = (await guest_client.get(ME)).json()["user"]
    assert me["time_zone"] is None
    r = await guest_client.patch(ME, json={"time_zone": "Europe/Berlin", "version": me["version"]})
    assert r.status_code == 200, r.text
    after = r.json()["user"]
    assert (after["time_zone"], after["locale"], after["version"]) == (
        "Europe/Berlin",
        me["locale"],
        me["version"] + 1,
    )
    assert (await guest_client.get(ME)).json()["user"]["time_zone"] == "Europe/Berlin"
    r = await guest_client.patch(ME, json={"time_zone": None, "version": after["version"]})
    assert r.status_code == 200, r.text
    assert r.json()["user"]["time_zone"] is None


async def test_leaving_a_field_out_keeps_it(member_client: AsyncClient) -> None:
    version = await _version(member_client)
    r = await member_client.patch(ME, json={"time_zone": "Asia/Tokyo", "version": version})
    r = await member_client.patch(ME, json={"locale": "en", "version": r.json()["user"]["version"]})
    assert (r.json()["user"]["time_zone"], r.json()["user"]["locale"]) == ("Asia/Tokyo", "en")
    r = await member_client.patch(
        ME, json={"time_zone": "Asia/Tokyo", "version": r.json()["user"]["version"]}
    )
    assert r.json()["user"]["locale"] == "en"


async def test_only_iana_zone_names_are_taken(member_client: AsyncClient) -> None:
    version = await _version(member_client)
    for bad in ("Mars/Olympus", "localtime", "Factory", "", "+01:00", "x" * 65):
        r = await member_client.patch(ME, json={"time_zone": bad, "version": version})
        assert r.status_code == 422, bad
        if len(bad) <= 64:
            assert r.json()["error"]["code"] == "users.invalid_time_zone", bad
    assert (await member_client.get(ME)).json()["user"]["version"] == version


async def test_a_time_zone_change_with_a_stale_version_answers_409(
    member_client: AsyncClient,
) -> None:
    version = await _version(member_client)
    assert (await member_client.patch(ME, json={"locale": "en", "version": version})).is_success
    r = await member_client.patch(ME, json={"time_zone": "Europe/Berlin", "version": version})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "users.version_conflict")


async def test_a_time_zone_change_is_audited_and_stored(
    member_client: AsyncClient, member: User, session: AsyncSession
) -> None:
    version = await _version(member_client)
    await member_client.patch(ME, json={"time_zone": "America/New_York", "version": version})
    entry = (await session.scalars(select(AuditLog).where(AuditLog.action == "user.updated"))).one()
    assert entry.details == {"changes": {"time_zone": {"from": None, "to": "America/New_York"}}}
    await session.refresh(member)
    assert member.time_zone == "America/New_York"


async def test_setting_the_same_values_changes_nothing(member_client: AsyncClient) -> None:
    version = await _version(member_client)
    r = await member_client.patch(ME, json={"time_zone": None, "version": version})
    assert r.status_code == 200 and r.json()["user"]["version"] == version
