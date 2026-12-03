"""Who is synced (plan M10 decision 13, I15, task 13c): the organisation's switch and a
person's standing pause and resume her accounts; nothing is deleted, and an account
the provider refused stays refused."""

import uuid
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import SystemRole
from app.modules.audit.models import AuditLog
from app.modules.calendars.sync.models import (
    MAX_FAILURES,
    AccountState,
    CalendarAccount,
    CalendarLink,
)
from tests.factories_calendar_accounts import Syncing, connect, link, syncing
from tests.factories_purposes import sync_on

__all__ = ["syncing"]


async def _state(session: AsyncSession, account_id: str) -> tuple[str, int]:
    row = await session.scalar(
        select(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(account_id))
        .execution_options(populate_existing=True)
    )
    assert row is not None
    return AccountState(row.state).value, row.version


async def _audits(session: AsyncSession, action: str) -> list[tuple[str, dict[str, Any]]]:
    rows = await session.scalars(
        select(AuditLog).where(AuditLog.action == action).order_by(AuditLog.id)
    )
    return [(row.target_type, row.details or {}) for row in rows.all()]


async def test_the_switch_pauses_every_account(syncing: Syncing, session: AsyncSession) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    mine = await connect(syncing.client)
    linked = await link(syncing.client, mine["id"], "cal-a")
    failing = await connect(syncing.admin_client)
    refused = await connect(syncing.admin_client, "https://zwei-dav.example.com")
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(failing["id"]))
        .values(state=AccountState.FAILING, failures=MAX_FAILURES)
    )
    await session.execute(
        update(CalendarAccount)
        .where(CalendarAccount.id == uuid.UUID(refused["id"]))
        .values(state=AccountState.NEEDS_RECONNECT)
    )
    _, before = await _state(session, mine["id"])

    await sync_on(syncing.admin_client, False)
    assert await _state(session, mine["id"]) == ("paused", before + 1)
    assert (await _state(session, failing["id"]))[0] == "paused"
    assert (await _state(session, refused["id"]))[0] == "needs_reconnect"
    assert await session.get(CalendarLink, uuid.UUID(linked["id"])) is not None
    assert await _audits(session, "calendar.sync_paused") == [("organization", {"count": 2})]
    listed = await syncing.client.get(f"/api/calendar/accounts/{mine['id']}")
    assert listed.json()["state"] == "paused"  # reading works while the switch is off

    await sync_on(syncing.admin_client)
    assert await _state(session, mine["id"]) == ("active", before + 2)
    assert (await _state(session, failing["id"]))[0] == "failing"  # its count stays
    assert (await _state(session, refused["id"]))[0] == "needs_reconnect"
    assert await _audits(session, "calendar.sync_resumed") == [("organization", {"count": 2})]


async def test_deactivating_a_person_pauses_her_accounts(
    syncing: Syncing, session: AsyncSession
) -> None:
    mine = await connect(syncing.client)
    theirs = await connect(syncing.admin_client)
    users = "/api/admin/users"
    gone = await syncing.admin_client.post(f"{users}/{syncing.person.id}/deactivate")
    assert gone.status_code == 204, gone.text
    assert (await _state(session, mine["id"]))[0] == "paused"
    assert (await _state(session, theirs["id"]))[0] == "active"
    assert await _audits(session, "calendar.sync_paused") == [("user", {"count": 1})]
    back = await syncing.admin_client.post(f"{users}/{syncing.person.id}/reactivate")
    assert back.status_code == 204, back.text
    assert (await _state(session, mine["id"]))[0] == "active"
    assert await _audits(session, "calendar.sync_resumed") == [("user", {"count": 1})]


async def test_making_a_person_a_guest_pauses_her_accounts(
    syncing: Syncing, session: AsyncSession
) -> None:
    mine = await connect(syncing.client)
    url = f"/api/admin/users/{syncing.person.id}"

    version = syncing.person.version

    async def role(value: SystemRole, version: int) -> int:
        r = await syncing.admin_client.patch(url, json={"system_role": value, "version": version})
        assert r.status_code == 200, r.text
        changed: int = r.json()["version"]
        return changed

    version = await role(SystemRole.GUEST, version)
    assert (await _state(session, mine["id"]))[0] == "paused"
    await role(SystemRole.MEMBER, version)
    assert (await _state(session, mine["id"]))[0] == "active"


async def test_a_person_reactivated_while_the_switch_is_off_stays_paused(
    syncing: Syncing, session: AsyncSession
) -> None:
    mine = await connect(syncing.client)
    users = "/api/admin/users"
    await syncing.admin_client.post(f"{users}/{syncing.person.id}/deactivate")
    await sync_on(syncing.admin_client, False)
    await syncing.admin_client.post(f"{users}/{syncing.person.id}/reactivate")
    assert (await _state(session, mine["id"]))[0] == "paused"
    await sync_on(syncing.admin_client)
    assert (await _state(session, mine["id"]))[0] == "active"


async def test_removing_a_person_removes_her_accounts_links_conflicts_feeds_and_reminders(
    syncing: Syncing, session: AsyncSession
) -> None:
    """A rejected self-registration's account is deleted (`AccountRemoval`); what she
    linked goes with it, by the foreign keys."""
    from app.modules.calendars.feed_models import CalendarFeed  # noqa: PLC0415
    from app.modules.calendars.reminder_models import CalendarEventReminder  # noqa: PLC0415
    from app.modules.calendars.sync.conflict_models import CalendarSyncConflict  # noqa: PLC0415
    from app.modules.users.removal_repository import AccountRemoval  # noqa: PLC0415
    from tests.factories_feeds import feeds_on, new_feed  # noqa: PLC0415

    syncing.fake.calendar("cal-a", "Arbeit")
    mine = await connect(syncing.client)
    linked = await link(syncing.client, mine["id"], "cal-a")
    made = await syncing.client.post(
        f"/api/calendars/{linked['calendar_id']}/events",
        json={"title": "X", "starts_at": "2026-11-24T09:00:00Z", "ends_at": "2026-11-24T10:00:00Z"},
    )
    assert made.status_code == 201, made.text
    await feeds_on(syncing.admin_client)
    await new_feed(syncing.client)
    session.add(
        CalendarSyncConflict(
            org_id=syncing.person.org_id,
            user_id=syncing.person.id,
            account_id=uuid.UUID(mine["id"]),
            remote_deleted=False,
            kept={"title": "X"},
        )
    )
    await session.flush()
    held = {
        CalendarAccount: CalendarAccount.user_id == syncing.person.id,
        CalendarLink: CalendarLink.account_id == uuid.UUID(mine["id"]),
        CalendarSyncConflict: CalendarSyncConflict.user_id == syncing.person.id,
        CalendarFeed: CalendarFeed.user_id == syncing.person.id,
        CalendarEventReminder: CalendarEventReminder.user_id == syncing.person.id,
    }

    async def counts() -> dict[str, int]:
        found = {}
        for model, where in held.items():
            rows = await session.scalars(select(model.id).where(where))  # type: ignore[attr-defined]
            found[model.__name__] = len(rows.all())
        return found

    assert set((await counts()).values()) == {1}
    await AccountRemoval(session).delete_never_active(syncing.person.org_id, syncing.person.id)
    assert set((await counts()).values()) == {0}
