"""A change to an account lets a round's lease go and makes it due at once (review
R13c-1), and the person's own pause (rulings on task 13c): `PUT
/api/calendar/accounts/{id}` with `paused` and `version`, which neither the switch nor
her standing resumes."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.calendars.sync.models import AccountState, CalendarAccount
from tests.factories_calendar_accounts import ACCOUNTS, LINKS, Syncing, connect, link, syncing
from tests.factories_purposes import sync_on

__all__ = ["syncing"]

LATER = timedelta(hours=3)
USERS = "/api/admin/users"


async def _row(session: AsyncSession, account_id: str) -> CalendarAccount:
    found = await session.scalar(
        select(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(account_id))
        .execution_options(populate_existing=True)
    )
    assert found is not None
    return found


async def _leased(session: AsyncSession, account_id: str) -> datetime:
    """The account as a running round holds it: leased, due later."""
    now = datetime.now(UTC)
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(account_id))
        .values(leased_until=now + timedelta(minutes=10), next_sync_at=now + LATER)
    )
    return now


async def _let_go(session: AsyncSession, account_id: str, since: datetime) -> None:
    row = await _row(session, account_id)
    assert row.leased_until is None
    assert row.next_sync_at < since + LATER


async def test_every_change_of_her_links_lets_the_lease_go(
    syncing: Syncing, session: AsyncSession
) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    syncing.fake.calendar("cal-b", "Familie")
    made = await connect(syncing.client)
    first = await link(syncing.client, made["id"], "cal-a")

    since = await _leased(session, made["id"])
    await link(syncing.client, made["id"], "cal-b")
    await _let_go(session, made["id"], since)

    since = await _leased(session, made["id"])
    r = await syncing.client.patch(
        f"{LINKS}/{first['id']}", json={"mode": "read_only", "version": first["version"]}
    )
    assert r.status_code == 200, r.text
    await _let_go(session, made["id"], since)

    since = await _leased(session, made["id"])
    gone = await syncing.client.delete(f"{LINKS}/{first['id']}")
    assert gone.status_code == 204, gone.text
    await _let_go(session, made["id"], since)

    since = await _leased(session, made["id"])
    version = (await _row(session, made["id"])).version
    access = await syncing.client.put(
        f"{ACCOUNTS}/{made['id']}/access",
        json={"username": "anna", "password": "neu-456", "version": version},
    )
    assert access.status_code == 200, access.text
    await _let_go(session, made["id"], since)


async def test_sync_now_lets_the_lease_of_a_stopped_round_go(
    syncing: Syncing, session: AsyncSession
) -> None:
    """M10c-B-1: „Jetzt abgleichen“ lets a round's lease go (a worker that stopped
    mid-round keeps it 10 minutes) and raises the version, so the round, should it still
    run, writes nothing more; never due before `not_before` (a provider's wait)."""
    made = await connect(syncing.client)
    since = await _leased(session, made["id"])
    version = (await _row(session, made["id"])).version
    r = await syncing.client.post(f"{ACCOUNTS}/{made['id']}/sync")
    assert r.status_code == 202, r.text
    assert r.json()["version"] == version + 1
    await _let_go(session, made["id"], since)

    wait = since + timedelta(minutes=30)
    await _leased(session, made["id"])
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(made["id"]))
        .values(not_before=wait)
    )
    r = await syncing.client.post(f"{ACCOUNTS}/{made['id']}/sync")
    assert r.status_code == 202, r.text
    row = await _row(session, made["id"])
    assert (row.leased_until, row.next_sync_at) == (None, wait)


async def test_the_switch_and_her_standing_let_the_lease_go(
    syncing: Syncing, session: AsyncSession
) -> None:
    made = await connect(syncing.client)
    await _leased(session, made["id"])
    await sync_on(syncing.admin_client, False)
    assert (await _row(session, made["id"])).leased_until is None
    since = await _leased(session, made["id"])
    await sync_on(syncing.admin_client)
    await _let_go(session, made["id"], since)

    await _leased(session, made["id"])
    await syncing.admin_client.post(f"{USERS}/{syncing.person.id}/deactivate")
    assert (await _row(session, made["id"])).leased_until is None
    since = await _leased(session, made["id"])
    await syncing.admin_client.post(f"{USERS}/{syncing.person.id}/reactivate")
    await _let_go(session, made["id"], since)


async def _pause(client: Any, account_id: str, paused: bool, version: int) -> Any:
    return await client.put(f"{ACCOUNTS}/{account_id}", json={"paused": paused, "version": version})


async def test_she_pauses_and_resumes_her_account(syncing: Syncing, session: AsyncSession) -> None:
    made = await connect(syncing.client)
    since = await _leased(session, made["id"])
    r = await _pause(syncing.client, made["id"], True, 1)
    assert r.status_code == 200, r.text
    assert (r.json()["state"], r.json()["last_code"], r.json()["version"]) == (
        "paused",
        "calendar_sync.paused_by_person",
        2,
    )
    assert (await _row(session, made["id"])).leased_until is None
    stale = await _pause(syncing.client, made["id"], False, 1)
    assert (stale.status_code, stale.json()["error"]["code"]) == (
        409,
        "calendar_sync.account_version_conflict",
    )
    again = await _pause(syncing.client, made["id"], True, 2)  # changes nothing
    assert (again.status_code, again.json()["version"]) == (200, 2)

    await _leased(session, made["id"])
    back = await _pause(syncing.client, made["id"], False, 2)
    assert back.status_code == 200, back.text
    assert (back.json()["state"], back.json()["last_code"], back.json()["version"]) == (
        "active",
        None,
        3,
    )
    await _let_go(session, made["id"], since)
    audits = await session.scalars(
        select(AuditLog.action)
        .where(AuditLog.target_id == uuid.UUID(made["id"]))
        .order_by(AuditLog.id)
    )
    assert [a for a in audits.all() if a.startswith("calendar.account_")] == [
        "calendar.account_connected",
        "calendar.account_paused",
        "calendar.account_resumed",
    ]


async def test_her_pause_outlasts_the_switch_and_her_standing(
    syncing: Syncing, session: AsyncSession
) -> None:
    mine = await connect(syncing.client)
    other = await connect(syncing.client, "https://zwei-dav.example.com")
    assert (await _pause(syncing.client, mine["id"], True, 1)).status_code == 200

    await sync_on(syncing.admin_client, False)
    await sync_on(syncing.admin_client)
    assert (await _row(session, mine["id"])).state == AccountState.PAUSED
    assert (await _row(session, other["id"])).state == AccountState.ACTIVE

    await syncing.admin_client.post(f"{USERS}/{syncing.person.id}/deactivate")
    await syncing.admin_client.post(f"{USERS}/{syncing.person.id}/reactivate")
    row = await _row(session, mine["id"])
    assert (row.state, row.last_code) == (AccountState.PAUSED, "calendar_sync.paused_by_person")
    assert (await _row(session, other["id"])).state == AccountState.ACTIVE


async def test_a_pause_by_the_switch_becomes_hers_when_she_pauses(
    syncing: Syncing, session: AsyncSession
) -> None:
    mine = await connect(syncing.client)
    await sync_on(syncing.admin_client, False)
    version = (await _row(session, mine["id"])).version
    r = await _pause(syncing.client, mine["id"], True, version)  # works while it is off
    assert r.status_code == 200, r.text
    refused = await _pause(syncing.client, mine["id"], False, version + 1)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    await sync_on(syncing.admin_client)
    assert (await _row(session, mine["id"])).state == AccountState.PAUSED


async def test_a_refused_account_is_not_paused(syncing: Syncing, session: AsyncSession) -> None:
    made = await connect(syncing.client)
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(made["id"]))
        .values(state=AccountState.NEEDS_RECONNECT)
    )
    r = await _pause(syncing.client, made["id"], True, 1)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "calendar_sync.not_syncing")
    theirs = await connect(syncing.admin_client, "https://drei-dav.example.com")
    hidden = await _pause(syncing.client, theirs["id"], True, 1)
    assert (hidden.status_code, hidden.json()["error"]["code"]) == (
        404,
        "calendar_sync.account_not_found",
    )
