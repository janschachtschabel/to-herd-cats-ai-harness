"""The conflicts kept for a person (plan M10 decision 14, task 13c): the local version
that lost, read-only and hers alone; she dismisses one; no route writes one back."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from tests.factories_calendar_accounts import CONFLICTS, Syncing, connect, syncing
from tests.route_table import ROUTES

__all__ = ["syncing"]

KEPT = {"title": "Meine Fassung", "starts_at": "2026-11-24T09:00:00+00:00", "overrides": []}


async def _conflict(
    session: AsyncSession, syncing: Syncing, account_id: str, *, admin: bool = False
) -> CalendarSyncConflict:
    owner = syncing.admin if admin else syncing.person
    row = CalendarSyncConflict(
        org_id=owner.org_id,
        user_id=owner.id,
        account_id=uuid.UUID(account_id),
        event_id=None,
        remote_deleted=True,
        kept=KEPT,
    )
    session.add(row)
    await session.flush()
    return row


async def test_the_conflict_list_shows_the_kept_version_read_only_to_its_person_only(
    syncing: Syncing, session: AsyncSession
) -> None:
    mine = await _conflict(session, syncing, (await connect(syncing.client))["id"])
    theirs = await _conflict(
        session, syncing, (await connect(syncing.admin_client))["id"], admin=True
    )
    r = await syncing.client.get(CONFLICTS)
    assert r.status_code == 200, r.text
    [item] = r.json()["items"]
    assert item == {
        "id": str(mine.id),
        "account_id": str(mine.account_id),
        "event_id": None,
        "remote_deleted": True,
        "kept": KEPT,
        "created_at": item["created_at"],
    }
    one = await syncing.client.get(f"{CONFLICTS}/{mine.id}")
    assert (one.status_code, one.json()["kept"]) == (200, KEPT)
    for client, other in ((syncing.admin_client, mine), (syncing.client, theirs)):
        for method in ("GET", "DELETE"):
            refused = await client.request(method, f"{CONFLICTS}/{other.id}")
            assert (refused.status_code, refused.json()["error"]["code"]) == (
                404,
                "calendar_sync.conflict_not_found",
            ), (method, other.id)
    admins = await syncing.admin_client.get(CONFLICTS)
    assert [c["id"] for c in admins.json()["items"]] == [str(theirs.id)]


def test_no_route_writes_a_conflict_back() -> None:
    """`ROUTES` is every route there is (`test_route_table.py`)."""
    writes = {(method, path) for method, path, _ in ROUTES if path.startswith(CONFLICTS)}
    assert writes == {
        ("GET", CONFLICTS),
        ("GET", f"{CONFLICTS}/{{conflict_id}}"),
        ("DELETE", f"{CONFLICTS}/{{conflict_id}}"),
    }


async def test_dismissing_a_conflict_removes_it(syncing: Syncing, session: AsyncSession) -> None:
    mine = await _conflict(session, syncing, (await connect(syncing.client))["id"])
    gone = await syncing.client.delete(f"{CONFLICTS}/{mine.id}")
    assert gone.status_code == 204, gone.text
    left = select(CalendarSyncConflict.id).where(CalendarSyncConflict.id == mine.id)
    assert await session.scalar(left) is None
    again = await syncing.client.delete(f"{CONFLICTS}/{mine.id}")
    assert again.status_code == 404
