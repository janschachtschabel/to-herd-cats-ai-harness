"""Choosing the copy target of an account through the API (plan M10 task 16, decision
15): `PUT /api/calendar/accounts/{id}/copy-target` at the account's version."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from tests.factories_calendar_accounts import ACCOUNTS, LINKS, Syncing, connect, link, syncing
from tests.factories_purposes import sync_on

__all__ = ["syncing"]


async def _target(syncing: Syncing, account: dict[str, Any], link_id: str | None, version: int):  # type: ignore[no-untyped-def]
    return await syncing.client.put(
        f"{ACCOUNTS}/{account['id']}/copy-target",
        json={"link_id": link_id, "version": version},
    )


async def test_setting_the_copy_target_with_a_stale_version_answers_409(
    syncing: Syncing,
) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    assert made["copy_link_id"] is None
    linked = await link(syncing.client, made["id"], "cal-a")
    version = (await syncing.client.get(f"{ACCOUNTS}/{made['id']}")).json()["version"]
    chosen = await _target(syncing, made, linked["id"], version)
    assert chosen.status_code == 200, chosen.text
    assert chosen.json()["copy_link_id"] == linked["id"]
    assert chosen.json()["version"] == version + 1
    stale = await _target(syncing, made, None, version)
    assert (stale.status_code, stale.json()["error"]["code"]) == (
        409,
        "calendar_sync.account_version_conflict",
    )
    cleared = await _target(syncing, made, None, version + 1)
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["copy_link_id"] is None


async def test_the_copy_target_is_a_two_way_link_of_the_same_account(syncing: Syncing) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    syncing.fake.calendar("cal-b", "Feiertage", writable=False)
    first, second = await connect(syncing.client), await connect(syncing.client)
    read_only = await link(syncing.client, first["id"], "cal-b", mode="read_only")
    other = await link(syncing.client, second["id"], "cal-a")
    version = (await syncing.client.get(f"{ACCOUNTS}/{first['id']}")).json()["version"]
    refused = await _target(syncing, first, read_only["id"], version)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        409,
        "calendar_sync.copy_target_not_two_way",
    )
    elsewhere = await _target(syncing, first, other["id"], version)
    assert (elsewhere.status_code, elsewhere.json()["error"]["code"]) == (
        422,
        "calendar_sync.copy_target_invalid",
    )
    unknown = await _target(syncing, first, "00000000-0000-0000-0000-000000000001", version)
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (
        422,
        "calendar_sync.copy_target_invalid",
    )


async def test_the_copy_target_keeps_two_way(syncing: Syncing, session: AsyncSession) -> None:
    """Review R16-5: its copies are written there; another target first."""
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-a")
    version = (await syncing.client.get(f"{ACCOUNTS}/{made['id']}")).json()["version"]
    assert (await _target(syncing, made, linked["id"], version)).status_code == 200
    for mode in ("read_only", "busy_only"):
        moved = await syncing.client.patch(
            f"{LINKS}/{linked['id']}", json={"mode": mode, "version": linked["version"]}
        )
        assert (moved.status_code, moved.json()["error"]["code"]) == (
            409,
            "calendar_sync.copy_target_mode",
        )
    assert (await _target(syncing, made, None, version + 1)).status_code == 200
    moved = await syncing.client.patch(
        f"{LINKS}/{linked['id']}", json={"mode": "read_only", "version": linked["version"]}
    )
    assert moved.status_code == 200, moved.text
    assert await _actions(session, "calendar.copy_target_set") == [
        {"link_id": linked["id"]},
        {"link_id": None},
    ]


async def test_unlinking_the_copy_target_clears_it_audited(
    syncing: Syncing, session: AsyncSession
) -> None:
    """Review R16-16: every clearing is audited, also the one unlinking makes."""
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-a")
    version = (await syncing.client.get(f"{ACCOUNTS}/{made['id']}")).json()["version"]
    assert (await _target(syncing, made, linked["id"], version)).status_code == 200
    assert (await syncing.client.delete(f"{LINKS}/{linked['id']}")).status_code == 204
    after = (await syncing.client.get(f"{ACCOUNTS}/{made['id']}")).json()
    assert after["copy_link_id"] is None
    assert await _actions(session, "calendar.copy_target_set") == [
        {"link_id": linked["id"]},
        {"link_id": None},
    ]


async def _actions(session: AsyncSession, action: str) -> list[dict[str, Any]]:
    rows = await session.scalars(
        select(AuditLog).where(AuditLog.action == action).order_by(AuditLog.id)
    )
    return [row.details or {} for row in rows.all()]


async def test_another_persons_account_or_no_sync_right(syncing: Syncing) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-a")
    version = (await syncing.client.get(f"{ACCOUNTS}/{made['id']}")).json()["version"]
    theirs = await syncing.admin_client.put(
        f"{ACCOUNTS}/{made['id']}/copy-target", json={"link_id": linked["id"], "version": version}
    )
    assert (theirs.status_code, theirs.json()["error"]["code"]) == (
        404,
        "calendar_sync.account_not_found",
    )
    await sync_on(syncing.admin_client, enabled=False)
    version = (await syncing.client.get(f"{ACCOUNTS}/{made['id']}")).json()["version"]
    refused = await _target(syncing, made, linked["id"], version)
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        403,
        "auth.permission_denied",
    )
    assert (await _target(syncing, made, None, version)).status_code == 200  # clearing works
