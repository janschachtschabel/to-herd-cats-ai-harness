"""The private event on the iCalendar export path (plan M10 review focus 2, task 7b): a
reader of its calendar who sees it only as "busy" gets its times and nothing else,
under a UID made for her (stable across her exports, another reader's differs, never
the real one); without HERD_SECRET_KEY it is left out and counted, never a plain copy.
An outsider gets 404. Its organiser's export carries it in full; an admin's (the named
way) too, audited."""

import re
import uuid
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.audit.models import AuditLog
from app.modules.calendars import exporting
from app.modules.calendars.ical import reading
from app.modules.users.models import User
from tests.app_session import reading_beside
from tests.factories import login
from tests.factories_calendar import SECRET, PrivateEvent, actor_of

BUSY_UID = re.compile(r"^UID:([0-9a-f]{32}@busy\.invalid)\r?$", re.M)


def _unfold(data: bytes) -> str:
    return data.decode().replace("\r\n ", "")


async def _calendar(client: AsyncClient, p: PrivateEvent) -> Any:
    return await client.get(f"/api/calendars/{p.calendar['id']}/export.ics")


async def _event(client: AsyncClient, p: PrivateEvent) -> Any:
    return await client.get(f"/api/events/{p.event['id']}.ics")


async def test_a_private_event_is_only_busy_on_every_path(
    private_event: PrivateEvent, secret_key: None, make_client: Any, owner_user: User
) -> None:
    p = private_event
    shown = await _calendar(p.reader_client, p)
    assert shown.status_code == 200, shown.text
    text = _unfold(shown.content)
    assert SECRET not in text and p.event["uid"] not in text
    assert shown.headers["X-Herd-Calendar-Omitted"] == "0"
    [uid] = BUSY_UID.findall(text)
    assert "CLASS:PRIVATE" in text and "SUMMARY" not in text and "ORGANIZER" not in text
    [busy] = reading.parse(shown.content, default_zone="UTC", limit=10).events
    assert busy.series.rrule == "FREQ=WEEKLY;COUNT=4" and busy.content.title == ""
    again = _unfold((await _calendar(p.reader_client, p)).content)
    assert BUSY_UID.findall(again) == [uid]  # stable for her

    one = await _event(p.reader_client, p)
    assert one.status_code == 200, one.text
    assert SECRET not in _unfold(one.content) and BUSY_UID.findall(_unfold(one.content)) == [uid]

    for answer in (await _calendar(p.outsider_client, p), await _event(p.outsider_client, p)):
        assert answer.status_code == 404 and SECRET not in answer.text

    own = _unfold((await _calendar(p.organiser_client, p)).content)
    assert f"SUMMARY:{SECRET}-Titel" in own and f"UID:{p.event['uid']}" in own


async def test_another_reader_gets_another_uid(
    private_event: PrivateEvent, secret_key: None, make_client: Any, make_user: Any, session: Any
) -> None:
    from app.core.permissions import SpaceRole
    from app.core.principal import Principal
    from app.modules.spaces.repository import SpaceRepository

    p = private_event
    second = await make_user()
    await SpaceRepository(session).set_member(
        p.space.id, Principal.user(second.id), SpaceRole.VIEWER
    )
    client = await make_client(csrf=True)
    await login(client, second.email)
    mine = BUSY_UID.findall(_unfold((await _calendar(p.reader_client, p)).content))
    theirs = BUSY_UID.findall(_unfold((await _calendar(client, p)).content))
    assert mine and theirs and mine != theirs


async def test_without_a_secret_key_a_redacted_event_is_left_out(
    private_event: PrivateEvent, monkeypatch: pytest.MonkeyPatch
) -> None:
    p = private_event
    monkeypatch.setattr(get_settings(), "secret_key", None)
    shown = await _calendar(p.reader_client, p)
    assert shown.status_code == 200, shown.text
    assert shown.headers["X-Herd-Calendar-Omitted"] == "1"
    assert "BEGIN:VEVENT" not in shown.text and SECRET not in shown.text
    one = await _event(p.reader_client, p)
    assert one.status_code == 503, one.text
    assert one.json()["error"]["code"] == "calendar.secret_key_missing"
    assert SECRET not in one.text
    own = await _calendar(p.organiser_client, p)
    assert own.headers["X-Herd-Calendar-Omitted"] == "0" and SECRET in own.text


async def test_an_admins_export_names_it_in_full_and_is_audited(
    private_event: PrivateEvent, owner_user: User, make_client: Any, session: AsyncSession
) -> None:
    p = private_event
    admin = await make_client(csrf=True)
    await login(admin, owner_user.email)
    shown = await _calendar(admin, p)
    assert shown.status_code == 200, shown.text
    assert f"SUMMARY:{SECRET}-Titel" in _unfold(shown.content)
    actions = set(
        (
            await session.scalars(select(AuditLog.action).where(AuditLog.actor_id == owner_user.id))
        ).all()
    )
    assert {"calendar.private_read", "space.admin_access"} <= actions


async def test_a_private_event_after_the_admins_audit_goes_as_busy(
    private_event: PrivateEvent, secret_key: None, owner_user: User, session: AsyncSession
) -> None:
    """The stream reads on a session of its own after the audit: a private row it
    finds that the audit did not name (made since) is never shown in full unaudited."""
    p = private_event
    admin = await actor_of(session, owner_user)
    export = await exporting.prepare_calendar(
        session, admin, uuid.UUID(p.calendar["id"]), get_settings()
    )
    assert uuid.UUID(p.event["id"]) in export.audited
    later = replace(export, audited=frozenset())
    now = datetime.now(UTC)
    async with reading_beside(session) as reading:  # the stream rolls back per page
        chunks = [c async for c in exporting.calendar_chunks(reading, admin, later, now)]
    text = _unfold(b"".join(chunks))
    assert SECRET not in text and len(BUSY_UID.findall(text)) == 1


async def test_a_private_override_alone_is_a_busy_instance_under_her_uid(
    private_event: PrivateEvent, secret_key: None
) -> None:
    """R7b-1: an override's file names its occurrence of the series under the UID the
    reader's calendar export gives that series; busy only, nothing of its content."""
    from tests.test_event_writes import patch

    p = private_event
    occurrence = {"scope": "this", "occurrence": "2026-11-30T10:00:00"}
    override = (
        await patch(p.organiser_client, p.event, title=f"{SECRET}-Einzeln", query=occurrence)
    ).json()["event"]
    [uid] = set(BUSY_UID.findall(_unfold((await _calendar(p.reader_client, p)).content)))
    one = await p.reader_client.get(f"/api/events/{override['id']}.ics")
    assert one.status_code == 200, one.text
    text = _unfold(one.content)
    assert SECRET not in text and BUSY_UID.findall(text) == [uid]
    assert "RECURRENCE-ID;TZID=Europe/Berlin:20261130T100000" in text
    assert "SUMMARY" not in text and "CLASS:PRIVATE" in text
