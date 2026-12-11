"""Letting linked calendars go (plan M10 task 13c): unlinking one, disconnecting an
account (the events kept as a local calendar, or removed with the calendar archived,
as asked), a linked calendar is let go before it is archived, and every list is
paginated."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.models import Calendar, CalendarKind
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.models import CalendarAccount, CalendarLink
from app.modules.connectors.models import Connector
from tests.factories_calendar_accounts import (
    ACCOUNTS,
    CONFLICTS,
    LINKS,
    Syncing,
    connect,
    link,
    syncing,
)

__all__ = ["syncing"]


async def _event(client: AsyncClient, calendar_id: str, title: str = "Hier") -> str:
    r = await client.post(
        f"/api/calendars/{calendar_id}/events",
        json={
            "title": title,
            "starts_at": "2026-11-24T09:00:00Z",
            "ends_at": "2026-11-24T10:00:00Z",
        },
    )
    assert r.status_code == 201, r.text
    made: str = r.json()["id"]
    return made


async def _live(session: AsyncSession, calendar_id: str) -> int:
    found = await session.scalar(
        select(func.count())
        .select_from(CalendarEvent)
        .where(
            CalendarEvent.calendar_id == uuid.UUID(calendar_id),
            CalendarEvent.deleted_at.is_(None),
        )
    )
    return int(found or 0)


async def _two_links(syncing: Syncing) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    syncing.fake.calendar("cal-a", "Arbeit")
    syncing.fake.calendar("cal-b", "Sport")
    made = await connect(syncing.client)
    return (
        made,
        await link(syncing.client, made["id"], "cal-a"),
        await link(syncing.client, made["id"], "cal-b"),
    )


async def _actions(session: AsyncSession, action: str) -> list[dict[str, Any]]:
    rows = await session.scalars(select(AuditLog).where(AuditLog.action == action))
    return [row.details or {} for row in rows.all()]


async def test_unlinking_keeps_the_calendar_as_a_local_one(
    syncing: Syncing, session: AsyncSession
) -> None:
    _, kept, _ = await _two_links(syncing)
    await _event(syncing.client, kept["calendar_id"])
    r = await syncing.client.delete(f"{LINKS}/{kept['id']}")
    assert r.status_code == 204, r.text
    assert await session.get(CalendarLink, uuid.UUID(kept["id"])) is None
    calendar = await session.get(Calendar, uuid.UUID(kept["calendar_id"]))
    assert calendar is not None
    await session.refresh(calendar)
    assert (calendar.kind, calendar.archived_at) == (CalendarKind.LOCAL, None)
    assert await _live(session, kept["calendar_id"]) == 1
    [details] = await _actions(session, "calendar.unlinked")
    assert details == {
        "account_id": kept["account_id"],
        "calendar_id": kept["calendar_id"],
        "keep_events": True,
    }
    again = await syncing.client.delete(f"{LINKS}/{kept['id']}")
    assert (again.status_code, again.json()["error"]["code"]) == (
        404,
        "calendar_sync.link_not_found",
    )


async def test_disconnecting_keeps_or_removes_the_mirrored_calendars_as_asked(
    syncing: Syncing, session: AsyncSession
) -> None:
    made, first, second = await _two_links(syncing)
    await _event(syncing.client, first["calendar_id"])
    await _event(syncing.client, second["calendar_id"])
    other = await connect(syncing.client, "https://other-dav.example.com")
    syncing.fake.calendar("cal-c", "Familie")
    third = await link(syncing.client, other["id"], "cal-c")
    await _event(syncing.client, third["calendar_id"])
    account = await session.get(CalendarAccount, uuid.UUID(made["id"]))
    assert account is not None
    connector_id = account.connector_id

    stranger = await syncing.admin_client.delete(f"{ACCOUNTS}/{made['id']}")
    assert (stranger.status_code, stranger.json()["error"]["code"]) == (
        404,
        "calendar_sync.account_not_found",
    )
    removed = await syncing.client.delete(f"{ACCOUNTS}/{made['id']}", params={"keep_events": False})
    assert removed.status_code == 204, removed.text
    for gone in (first, second):
        calendar = await session.get(Calendar, uuid.UUID(gone["calendar_id"]))
        assert calendar is not None
        await session.refresh(calendar)
        assert calendar.archived_at is not None
        assert await _live(session, gone["calendar_id"]) == 0
    gone_account = select(CalendarAccount.id).where(CalendarAccount.id == uuid.UUID(made["id"]))
    assert await session.scalar(gone_account) is None
    assert await session.scalar(select(Connector.id).where(Connector.id == connector_id)) is None
    assert (await syncing.client.get(f"{ACCOUNTS}/{made['id']}")).status_code == 404
    [details] = await _actions(session, "calendar.account_disconnected")
    assert details == {"provider": "caldav", "links": 2, "keep_events": False}

    kept = await syncing.client.delete(f"{ACCOUNTS}/{other['id']}")  # keep_events by default
    assert kept.status_code == 204, kept.text
    calendar = await session.get(Calendar, uuid.UUID(third["calendar_id"]))
    assert calendar is not None
    await session.refresh(calendar)
    assert (calendar.kind, calendar.archived_at) == (CalendarKind.LOCAL, None)
    assert await _live(session, third["calendar_id"]) == 1


async def test_a_linked_calendar_is_let_go_before_it_is_archived(syncing: Syncing) -> None:
    syncing.fake.calendar("cal-a", "Arbeit")
    made = await connect(syncing.client)
    linked = await link(syncing.client, made["id"], "cal-a")
    r = await syncing.client.delete(
        f"/api/calendars/{linked['calendar_id']}", params={"version": 1}
    )
    assert (r.status_code, r.json()["error"]["code"]) == (409, "calendar.unlink_first")


async def test_accounts_links_and_conflicts_are_paginated(
    syncing: Syncing, session: AsyncSession
) -> None:
    first = await connect(syncing.client)
    await connect(syncing.client, "https://zwei-dav.example.com")
    await connect(syncing.admin_client)  # another's: never in her list
    page = await syncing.client.get(ACCOUNTS, params={"limit": 1})
    assert page.status_code == 200, page.text
    rest = await syncing.client.get(
        ACCOUNTS, params={"limit": 1, "cursor": page.json()["next_cursor"]}
    )
    assert rest.json()["next_cursor"] is None
    ids = [page.json()["items"][0]["id"], rest.json()["items"][0]["id"]]
    assert len(set(ids)) == 2 and first["id"] in ids

    for remote in ("cal-a", "cal-b"):
        syncing.fake.calendar(remote, remote)
        await link(syncing.client, first["id"], remote)
    links = await syncing.client.get(f"{ACCOUNTS}/{first['id']}/links", params={"limit": 1})
    more = await syncing.client.get(
        f"{ACCOUNTS}/{first['id']}/links",
        params={"limit": 1, "cursor": links.json()["next_cursor"]},
    )
    assert {links.json()["items"][0]["remote_id"], more.json()["items"][0]["remote_id"]} == {
        "cal-a",
        "cal-b",
    }
    assert more.json()["next_cursor"] is None

    for n in range(3):
        session.add(
            CalendarSyncConflict(
                org_id=syncing.person.org_id,
                user_id=syncing.person.id,
                account_id=uuid.UUID(first["id"]),
                remote_deleted=False,
                kept={"title": f"Fassung {n}"},
            )
        )
        await session.flush()
    seen: list[str] = []
    cursor = None
    while True:
        params: dict[str, Any] = {"limit": 2} | ({"cursor": cursor} if cursor else {})
        r = await syncing.client.get(CONFLICTS, params=params)
        assert r.status_code == 200, r.text
        seen += [item["kept"]["title"] for item in r.json()["items"]]
        cursor = r.json()["next_cursor"]
        if cursor is None:
            break
    assert seen == ["Fassung 2", "Fassung 1", "Fassung 0"]  # newest first
    too_many = await syncing.client.get(CONFLICTS, params={"limit": 101})
    assert too_many.status_code == 422
