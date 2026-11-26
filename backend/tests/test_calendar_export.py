"""Exporting events as iCalendar files (plan M10 task 7b, decision 10): one event
(`GET /api/events/{id}.ics`) or a whole calendar (`GET /api/calendars/{id}/export.ics`,
streamed page by page), with VTIMEZONEs, the stored SEQUENCE, the outside organiser,
the addresses and the reader's own reminders; whatever it writes reads back into the
same window."""

from datetime import UTC, datetime
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_database, get_reading_session
from app.modules.calendars import transfer_repository
from app.modules.calendars.ical import reading, writing
from app.modules.calendars.ical.drafts import InstanceDraft
from tests.factories import MakeUser, login
from tests.factories_calendar import logged_in, new_calendar, new_event, window
from tests.factories_ical import export_ics, ics, import_ics, vevent
from tests.factories_spaces import MakeSpace
from tests.test_event_writes import patch

NOV = ("2026-11-16T00:00:00Z", "2027-01-31T00:00:00Z")


async def _team(make_client: Any, make_user: MakeUser, make_space: MakeSpace) -> Any:
    author, viewer = await make_user(), await make_user()
    space = await make_space("team", members=[(author, "moderator"), (viewer, "viewer")])
    client = await logged_in(make_client, author)
    calendar = await new_calendar(client, space.id, "Team")
    return client, await logged_in(make_client, viewer), calendar["id"], space


async def _event_ics(client: AsyncClient, event_id: str) -> str:
    r = await client.get(f"/api/events/{event_id}.ics")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/calendar")
    assert "attachment" in r.headers["content-disposition"]
    return r.text.replace("\r\n ", "")  # unfolded


def _value(text: str, name: str) -> list[str]:
    return [line.split(":", 1)[1] for line in text.splitlines() if line.startswith(name + ":")]


async def test_a_time_change_raises_the_sequence_and_the_export_carries_it(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, _, calendar_id, _ = await _team(make_client, make_user, make_space)
    made = await new_event(client, calendar_id, title="Planung")
    assert _value(await _event_ics(client, made["id"]), "SEQUENCE") == ["0"]
    retitled = (await patch(client, made, title="Planung neu")).json()["event"]
    assert _value(await _event_ics(client, made["id"]), "SEQUENCE") == ["0"]
    r = await patch(
        client,
        retitled,
        starts_at="2026-11-23T14:00:00+01:00",
        ends_at="2026-11-23T15:00:00+01:00",
    )
    assert r.status_code == 200, r.text
    text = await _event_ics(client, made["id"])
    assert _value(text, "SEQUENCE") == ["1"]
    assert _value(text, "SUMMARY") == ["Planung neu"]
    assert "BEGIN:VTIMEZONE" in text and "DTSTART;TZID=Europe/Berlin:20261123T140000" in text


async def test_an_event_file_names_the_organiser_addresses_and_my_reminders(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, viewer, calendar_id, _ = await _team(make_client, make_user, make_space)
    alarm = "BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:x\r\nTRIGGER:-PT15M\r\nEND:VALARM"
    data = ics(
        vevent(
            "aussen@example.com",
            "SUMMARY:Von außen",
            "ORGANIZER;CN=Chefin:mailto:chefin@example.org",
            "ATTENDEE;CN=Gast;PARTSTAT=TENTATIVE:mailto:gast@example.org",
            "SEQUENCE:4",
            alarm,
        )
    )
    await import_ics(client, calendar_id, data)
    [made] = await window(client, *NOV)
    text = await _event_ics(client, made["event_id"])
    assert _value(text, "ORGANIZER") == ["mailto:chefin@example.org"]
    assert "mailto:gast@example.org" in text and "PARTSTAT=TENTATIVE" in text
    assert _value(text, "SEQUENCE") == ["4"]
    assert _value(text, "TRIGGER") == ["-PT15M"]
    theirs = await _event_ics(viewer, made["event_id"])
    assert "TRIGGER" not in theirs  # her reminders are her own
    assert "mailto:gast@example.org" in theirs


async def test_an_override_goes_alone_as_its_occurrence_and_reads_back_as_it(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """R7b-1: an override's file is a detached instance (the series' UID and its
    RECURRENCE-ID, no rule), whoever exports it; imported again it is that one
    override, and the series stays as it was."""
    client, _, calendar_id, _ = await _team(make_client, make_user, make_space)
    made = await new_event(client, calendar_id, rrule="FREQ=WEEKLY;COUNT=3")
    override = (
        await patch(
            client,
            made,
            title="Einzeln",
            query={"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        )
    ).json()["event"]
    text = await _event_ics(client, override["id"])
    assert "RRULE:FREQ=WEEKLY" not in text and text.count("BEGIN:VEVENT") == 1
    [instance] = reading.parse(text.encode(), default_zone="UTC", limit=10).events
    assert isinstance(instance, InstanceDraft) and instance.uid == made["uid"]
    assert instance.named == datetime(2026, 11, 30, 9, tzinfo=UTC)
    again = await import_ics(client, calendar_id, text.encode())
    assert (again["unchanged"], again["skipped"]) == (1, {}), again
    changed = text.replace("SUMMARY:Einzeln", "SUMMARY:Anders")
    written = await import_ics(client, calendar_id, changed.encode())
    assert (written["updated"], written["created"]) == (1, 0), written
    titles = [o["title"] for o in await window(client, *NOV)]
    assert titles == ["Termin", "Anders", "Termin"]
    series = (await client.get(f"/api/events/{made['id']}")).json()
    assert (series["rrule"], series["version"]) == ("FREQ=WEEKLY;COUNT=3", made["version"])


async def test_the_calendar_export_streams_every_event_in_pages(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, monkeypatch: pytest.MonkeyPatch
) -> None:
    client, viewer, calendar_id, _ = await _team(make_client, make_user, make_space)
    for n in range(5):
        await new_event(client, calendar_id, title=f"Termin {n}")
    monkeypatch.setattr(transfer_repository, "EXPORT_PAGE", 2)
    data = await export_ics(viewer, calendar_id)
    text = data.decode()
    assert text.count("BEGIN:VEVENT") == 5 and text.count("BEGIN:VTIMEZONE") == 1
    assert _value(text, "X-WR-CALNAME") == ["Team"]
    assert text.endswith("END:VCALENDAR\r\n")


async def test_only_readers_export(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, _, calendar_id, _ = await _team(make_client, make_user, make_space)
    made = await new_event(client, calendar_id)
    outsider = await logged_in(make_client, await make_user())
    r = await outsider.get(f"/api/calendars/{calendar_id}/export.ics")
    assert r.status_code == 404 and r.json()["error"]["code"] == "calendar.not_found"
    r = await outsider.get(f"/api/events/{made['id']}.ics")
    assert r.status_code == 404 and r.json()["error"]["code"] == "event.not_found"


async def test_export_then_import_into_an_empty_calendar_gives_the_same_window(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, _, calendar_id, space = await _team(make_client, make_user, make_space)
    await new_event(client, calendar_id, title="Einmal", description="Zeile 1\nZeile 2")
    series = await new_event(
        client,
        calendar_id,
        title="Woche",
        starts_at="2026-11-24T09:00:00+01:00",
        ends_at="2026-11-24T09:30:00+01:00",
        rrule="FREQ=WEEKLY;BYDAY=TU,TH;UNTIL=20261231T225959Z",
        exdates=["2026-12-01T09:00:00"],
    )
    r = await patch(
        client,
        series,
        title="Woche (verlegt)",
        starts_at="2026-12-03T16:00:00+01:00",
        ends_at="2026-12-03T17:00:00+01:00",
        query={"scope": "this", "occurrence": "2026-12-03T09:00:00"},
    )
    assert r.status_code == 200, r.text
    await new_event(
        client,
        calendar_id,
        title="Ganztägig",
        all_day=True,
        first_day="2026-12-24",
        last_day="2026-12-26",
        starts_at=None,
        ends_at=None,
        time_zone=None,
    )
    await new_event(
        client,
        calendar_id,
        title="New York",
        starts_at="2026-12-10T09:00:00-05:00",
        ends_at="2026-12-10T10:00:00-05:00",
        time_zone="America/New_York",
    )
    data = await export_ics(client, calendar_id)
    other = (await new_calendar(client, space.id, "Kopie"))["id"]
    result = await import_ics(client, other, data)
    assert (result["created"], result["skipped"]) == (4, {})

    def shape(items: list[dict[str, Any]], cal: str) -> list[tuple[Any, ...]]:
        return sorted(
            (o["start"], o["end"], o["title"], o["all_day"], o["recurrence_id"])
            for o in items
            if o["calendar_id"] == cal
        )

    before = shape(await window(client, *NOV, time_zone="Europe/Berlin"), calendar_id)
    after = shape(await window(client, *NOV, time_zone="Europe/Berlin"), other)
    assert len(before) > 10
    assert after == before


async def test_the_calendar_export_streams_on_its_own_session(
    real_db: Any, make_real_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On the production boundary: the request's session ends before the body is sent,
    the stream reads on a session of its own (`get_reading_session`)."""
    client = await make_real_client(csrf=True)
    await login(client, real_db.member_email)
    [mine] = (await client.get("/api/calendars")).json()["items"]
    for n in range(3):
        await new_event(client, mine["id"], title=f"Termin {n}")
    monkeypatch.setattr(transfer_repository, "EXPORT_PAGE", 2)
    data = await export_ics(client, mine["id"])
    assert data.decode().count("BEGIN:VEVENT") == 3


async def test_the_calendar_export_holds_no_transaction_while_any_chunk_is_sent(
    real_db: Any, real_app: Any, make_real_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review R8a-2: every chunk, the last (`END:VCALENDAR`) included, is sent with the
    reading session's transaction ended, though the query that finds no further page
    opens one."""
    client = await make_real_client(csrf=True)
    await login(client, real_db.member_email)
    [mine] = (await client.get("/api/calendars")).json()["items"]
    for n in range(3):
        await new_event(client, mine["id"], title=f"Termin {n}")
    monkeypatch.setattr(transfer_repository, "EXPORT_PAGE", 2)
    reading_sessions: list[AsyncSession] = []
    open_at: list[bool] = []

    async def _reading() -> Any:
        async with get_database().session_factory() as session:
            reading_sessions.append(session)
            try:
                yield session
            finally:
                await session.rollback()

    event, end = writing.Writer.event, writing.Writer.end

    def _event(self: writing.Writer, row: Any) -> bytes:
        open_at.append(reading_sessions[-1].in_transaction())
        return event(self, row)

    def _end() -> bytes:
        open_at.append(reading_sessions[-1].in_transaction())
        return end()

    real_app.dependency_overrides[get_reading_session] = _reading
    monkeypatch.setattr(writing.Writer, "event", _event)
    monkeypatch.setattr(writing.Writer, "end", staticmethod(_end))
    data = await export_ics(client, mine["id"])
    assert data.decode().count("BEGIN:VEVENT") == 3
    assert open_at == [False] * 4


async def test_every_ics_answer_is_stored_nowhere(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """Module review M10a, C-9: an event's and a calendar's `.ics` carry content a
    shared cache must never keep: `Cache-Control: no-store`."""
    client, _, calendar_id, _ = await _team(make_client, make_user, make_space)
    event = await new_event(client, calendar_id, title="Abstimmung")
    for url in (f"/api/events/{event['id']}.ics", f"/api/calendars/{calendar_id}/export.ics"):
        r = await client.get(url)
        assert (r.status_code, r.headers["cache-control"]) == (200, "no-store"), url
