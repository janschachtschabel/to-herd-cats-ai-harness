"""Importing an iCalendar file into a calendar (plan M10 task 7b, decision 10):
`calendar.moderate`, one transaction, matched by UID (the same UID updates its event,
unless that event is one the importer does not see in full; a tombstone's UID makes a
new one), at most `HERD_CALENDAR_IMPORT_MAX_BYTES` and 5,000 events; whatever is left
out is counted by code, never dropped silently. Attendees become addresses that
nothing sends to; alarms become the importer's reminders."""

import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import access
from app.core.config import get_settings
from app.core.outbox import EventOutbox
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.audit.models import AuditLog
from app.modules.calendars import importing
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.ical.problems import Skip
from app.modules.calendars.import_rows import EVENT_REFUSED
from app.modules.spaces.models import Space
from app.modules.spaces.repository import SpaceRepository
from app.modules.users.models import User
from tests.factories import MakeUser
from tests.factories_calendar import SECRET, PrivateEvent, logged_in, new_calendar, window
from tests.factories_ical import ics, import_file, import_ics, vevent
from tests.factories_reminders import my_reminders, remind
from tests.factories_spaces import MakeSpace
from tests.support.clamd_stub import EICAR, ClamdStub
from tests.test_event_writes import delete

NOV = ("2026-11-16T00:00:00Z", "2026-12-31T00:00:00Z")


@dataclass
class Team:
    space: Space
    moderator: User
    viewer: User
    client: AsyncClient
    viewer_client: AsyncClient
    calendar_id: str


@pytest.fixture
async def team(make_client: Any, make_user: MakeUser, make_space: MakeSpace) -> Team:
    moderator, viewer = await make_user(), await make_user()
    space = await make_space("team", members=[(moderator, "moderator"), (viewer, "viewer")])
    client = await logged_in(make_client, moderator)
    calendar = await new_calendar(client, space.id, "Team")
    return Team(
        space, moderator, viewer, client, await logged_in(make_client, viewer), calendar["id"]
    )


async def _rows(session: AsyncSession, calendar_id: str) -> int:
    count = await session.scalar(
        select(func.count())
        .select_from(CalendarEvent)
        .where(CalendarEvent.calendar_id == calendar_id, CalendarEvent.deleted_at.is_(None))
    )
    return int(count or 0)


def _titles(items: list[dict[str, Any]]) -> list[tuple[str, str | None]]:
    return [(o["start"], o["title"]) for o in items]


SERIES = vevent(
    "serie@example.com",
    "SUMMARY:Jour fixe",
    "RRULE:FREQ=WEEKLY;COUNT=3",
    start="20261123T090000",
)
MOVED = vevent(
    "serie@example.com",
    "SUMMARY:Jour fixe (verschoben)",
    "RECURRENCE-ID;TZID=Europe/Berlin:20261130T090000",
    start="20261130T140000",
)


async def test_import_bounds_and_counts_what_it_refuses(
    team: Team, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    data = ics(
        vevent("a@example.com", "SUMMARY:Eins"),
        vevent("b@example.com", "SUMMARY:Sekündlich", "RRULE:FREQ=SECONDLY"),
        vevent("c@example.com", "SUMMARY:Zwei", start="20261124T100000"),
        vevent("d@example.com", "SUMMARY:Drei", start="20261125T100000"),
        vevent("e@example.com", "SUMMARY:Vier", start="20261126T100000"),
    )
    monkeypatch.setattr(importing, "MAX_EVENTS", 3)  # 5,000 (`test_at_most_5000_events`)
    result = await import_ics(team.client, team.calendar_id, data)
    assert result["created"] == 3
    assert result["skipped"] == {"ical.rrule_unsupported": 1, "ical.over_limit": 1}
    assert result["updated"] == 0 and result["unchanged"] == 0
    assert await _rows(session, team.calendar_id) == 3

    # too large: 413 before anything is read, nothing written
    monkeypatch.setattr(get_settings(), "calendar_import_max_bytes", 1024)
    big = ics(*(vevent(f"x{n}@example.com", "SUMMARY:Groß") for n in range(20)))
    r = await import_file(team.client, team.calendar_id, big)
    assert r.status_code == 413, r.text
    assert r.json()["error"]["code"] == "calendar.import_too_large"
    assert await _rows(session, team.calendar_id) == 3


def test_at_most_5000_events() -> None:
    assert importing.MAX_EVENTS == 5000


async def test_a_series_beyond_the_dates_a_calendar_keeps_is_counted_not_cut(
    team: Team, session: AsyncSession
) -> None:
    dates = ",".join(f"{y}{m}01T100000" for y in range(2027, 2400) for m in ("01", "07"))
    data = ics(vevent("viele@example.com", f"RDATE;TZID=Europe/Berlin:{dates}"))
    result = await import_ics(team.client, team.calendar_id, data)
    assert result["created"] == 0
    assert result["skipped"] == {"ical.over_limit": 1}
    assert await _rows(session, team.calendar_id) == 0


async def test_the_import_bounds_its_expansion_work(
    team: Team, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A rule that matches rarely scans its periods to 2399 when its times are checked:
    once the import's work is spent, that event and every later one are counted and
    nothing of them is written."""
    sparse = "RRULE:FREQ=DAILY;BYMONTH=2;BYMONTHDAY=29;BYDAY=MO;COUNT=10"
    data = ics(
        vevent("erst@example.com", "SUMMARY:Erst"),
        vevent("selten@example.com", "SUMMARY:Selten", sparse),
        vevent("danach@example.com", "SUMMARY:Danach"),
    )
    monkeypatch.setattr(importing, "IMPORT_WORK", 50_000)
    result = await import_ics(team.client, team.calendar_id, data)
    assert result["created"] == 1
    assert result["skipped"] == {"ical.over_budget": 2}
    assert await _rows(session, team.calendar_id) == 1


async def test_a_file_too_costly_to_read_keeps_nothing(
    team: Team, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def costly(*args: Any, **kwargs: Any) -> Any:
        raise importing.ical_bounded.too_costly()

    monkeypatch.setattr(importing.ical_bounded, "parse_bounded", costly)
    r = await import_file(team.client, team.calendar_id, ics(vevent("a@example.com")))
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "calendar.import_too_costly"
    assert await _rows(session, team.calendar_id) == 0


async def test_only_moderators_import(team: Team, make_client: Any, make_user: MakeUser) -> None:
    data = ics(vevent("a@example.com", "SUMMARY:Eins"))
    r = await import_file(team.viewer_client, team.calendar_id, data)
    assert r.status_code == 403, r.text
    outsider = await logged_in(make_client, await make_user())
    r = await import_file(outsider, team.calendar_id, data)
    assert r.status_code == 404 and r.json()["error"]["code"] == "calendar.not_found"


async def test_importing_twice_updates_by_uid(team: Team, session: AsyncSession) -> None:
    first = await import_ics(team.client, team.calendar_id, ics(SERIES, MOVED))
    assert (first["created"], first["updated"]) == (1, 0)
    [event_id] = (
        await session.scalars(
            select(CalendarEvent.id).where(
                CalendarEvent.calendar_id == team.calendar_id, CalendarEvent.series_id.is_(None)
            )
        )
    ).all()
    assert _titles(await window(team.client, *NOV)) == [
        ("2026-11-23T08:00:00Z", "Jour fixe"),
        ("2026-11-30T13:00:00Z", "Jour fixe (verschoben)"),
        ("2026-12-07T08:00:00Z", "Jour fixe"),
    ]
    changed = SERIES.replace("SUMMARY:Jour fixe", "SUMMARY:Regeltermin")
    other = MOVED.replace("20261130T", "20261207T").replace("(verschoben)", "(anders)")
    second = await import_ics(team.client, team.calendar_id, ics(changed, other))
    assert (second["created"], second["updated"], second["unchanged"]) == (0, 1, 0)
    assert _titles(await window(team.client, *NOV)) == [
        ("2026-11-23T08:00:00Z", "Regeltermin"),
        ("2026-11-30T08:00:00Z", "Regeltermin"),
        ("2026-12-07T13:00:00Z", "Jour fixe (anders)"),
    ]
    read = (await team.client.get(f"/api/events/{event_id}")).json()
    assert read["title"] == "Regeltermin" and read["version"] == 2
    again = await import_ics(team.client, team.calendar_id, ics(changed, other))
    assert (again["created"], again["updated"], again["unchanged"]) == (0, 0, 1)
    assert await _rows(session, team.calendar_id) == 2  # the series and one override


async def test_reimport_after_delete_creates_the_event_again(
    team: Team, session: AsyncSession
) -> None:
    data = ics(vevent("wieder@example.com", "SUMMARY:Wieder"))
    await import_ics(team.client, team.calendar_id, data)
    [made] = [o for o in await window(team.client, *NOV)]
    event = (await team.client.get(f"/api/events/{made['event_id']}")).json()
    assert (await delete(team.client, event)).status_code == 204
    again = await import_ics(team.client, team.calendar_id, data)
    assert again["created"] == 1
    [back] = await window(team.client, *NOV)
    assert back["event_id"] != made["event_id"] and back["title"] == "Wieder"
    tombstones = await session.scalar(
        select(func.count())
        .select_from(CalendarEvent)
        .where(CalendarEvent.uid == "wieder@example.com", CalendarEvent.deleted_at.is_not(None))
    )
    assert tombstones == 1


async def test_import_never_overwrites_a_private_event_the_importer_cannot_see(
    private_event: PrivateEvent, make_client: Any, make_user: MakeUser, session: AsyncSession
) -> None:
    p = private_event
    other = await make_user()
    await SpaceRepository(session).set_member(
        p.space.id, Principal.user(other.id), SpaceRole.MODERATOR
    )
    importer = await logged_in(make_client, other)
    uid = p.event["uid"]
    data = ics(vevent(uid, "SUMMARY:Überschrieben", "RRULE:FREQ=WEEKLY;COUNT=4"))
    result = await import_ics(importer, p.calendar["id"], data)
    assert result["skipped"] == {"ical.private_untouched": 1}
    assert (result["created"], result["updated"]) == (0, 0)
    kept = (await p.organiser_client.get(f"/api/events/{p.event['id']}")).json()
    assert kept["title"] == f"{SECRET}-Titel" and kept["version"] == p.event["version"]


async def _admin_entries(session: AsyncSession, admin: User) -> set[tuple[str, object]]:
    rows = await session.execute(
        select(AuditLog.action, AuditLog.target_id).where(AuditLog.actor_id == admin.id)
    )
    return {(action, target) for action, target in rows.all()}


async def test_an_admins_import_over_a_private_event_reads_it_and_is_audited(
    private_event: PrivateEvent, owner_user: User, make_client: Any, session: AsyncSession
) -> None:
    """Writing over a private event by admin power reads it (an unchanged answer says
    the file matches it): `calendar.private_read` besides `calendar.admin_write`."""
    p = private_event
    admin = await logged_in(make_client, owner_user)
    data = ics(vevent(p.event["uid"], "SUMMARY:Überschrieben", "RRULE:FREQ=WEEKLY;COUNT=4"))
    result = await import_ics(admin, p.calendar["id"], data)
    assert result["updated"] == 1, result
    event_id = uuid.UUID(p.event["id"])
    entries = await _admin_entries(session, owner_user)
    assert {("calendar.private_read", event_id), ("calendar.admin_write", event_id)} <= entries


async def test_an_admins_refused_import_over_a_private_event_keeps_the_read(
    private_event: PrivateEvent,
    owner_user: User,
    make_client: Any,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    p = private_event

    async def refused(*_: Any, **__: Any) -> None:
        raise Skip(EVENT_REFUSED)

    monkeypatch.setattr(importing, "update", refused)
    admin = await logged_in(make_client, owner_user)
    data = ics(vevent(p.event["uid"], "SUMMARY:Überschrieben", "RRULE:FREQ=WEEKLY;COUNT=4"))
    result = await import_ics(admin, p.calendar["id"], data)
    assert result["skipped"] == {EVENT_REFUSED: 1}, result
    entries = await _admin_entries(session, owner_user)
    assert ("calendar.private_read", uuid.UUID(p.event["id"])) in entries


async def test_imported_attendees_are_addresses_never_sent(
    team: Team, session: AsyncSession
) -> None:
    data = ics(
        vevent(
            "gaeste@example.com",
            "SUMMARY:Mit Gästen",
            "ORGANIZER;CN=Chefin:mailto:chefin@example.org",
            "ATTENDEE;CN=Gast;PARTSTAT=ACCEPTED;ROLE=OPT-PARTICIPANT:mailto:gast@example.org",
            f"ATTENDEE;PARTSTAT=NEEDS-ACTION:mailto:{team.viewer.email}",
        )
    )
    await import_ics(team.client, team.calendar_id, data)
    [made] = await window(team.client, *NOV)
    r = await team.client.get(f"/api/events/{made['event_id']}/attendees")
    assert r.status_code == 200, r.text
    attendees = r.json()["items"]
    assert {(a["type"], a["email"], a["delivery"]) for a in attendees} == {
        ("email", "gast@example.org", "not_sent"),
        ("email", team.viewer.email, "not_sent"),
    }
    guest = next(a for a in attendees if a["email"] == "gast@example.org")
    assert (guest["name"], guest["role"], guest["response"]) == ("Gast", "optional", "accepted")
    invited = await session.scalar(
        select(func.count())
        .select_from(EventOutbox)
        .where(EventOutbox.type == "calendar_event.invited")
    )
    assert invited == 0


async def test_imported_alarms_become_my_reminders(team: Team) -> None:
    alarm = "BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:x\r\nTRIGGER:-PT30M\r\nEND:VALARM"
    await import_ics(team.client, team.calendar_id, ics(vevent("w@example.com", alarm)))
    [made] = await window(team.client, *NOV)
    mine = await team.client.get(f"/api/events/{made['event_id']}/reminders")
    assert mine.status_code == 200, mine.text
    assert mine.json()["minutes"] == [30]
    theirs = await team.viewer_client.get(f"/api/events/{made['event_id']}/reminders")
    assert theirs.json()["minutes"] == []


async def test_an_import_without_alarms_sets_no_reminder(team: Team) -> None:
    await import_ics(team.client, team.calendar_id, ics(vevent("o@example.com")))
    [made] = await window(team.client, *NOV)
    mine = await team.client.get(f"/api/events/{made['event_id']}/reminders")
    assert mine.json()["minutes"] == []


async def test_a_reimport_without_alarms_leaves_my_reminders(team: Team) -> None:
    """An event in the file without VALARM leaves the importer's reminders of it as
    they are (an outside file rarely carries alarms); one that carries VALARMs
    replaces them."""
    alarm = "BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:x\r\nTRIGGER:-PT15M\r\nEND:VALARM"
    await import_ics(team.client, team.calendar_id, ics(vevent("r@example.com", alarm)))
    [made] = await window(team.client, *NOV)
    await remind(team.client, made["event_id"], 30, 60)
    again = await import_ics(team.client, team.calendar_id, ics(vevent("r@example.com")))
    assert again["unchanged"] == 1, again
    assert await my_reminders(team.client, made["event_id"]) == [30, 60]
    alarmed = await import_ics(team.client, team.calendar_id, ics(vevent("r@example.com", alarm)))
    assert alarmed["updated"] == 1, alarmed
    assert await my_reminders(team.client, made["event_id"]) == [15]


async def test_an_outside_organiser_is_kept_and_shown(team: Team) -> None:
    data = ics(vevent("orga@example.com", "ORGANIZER;CN=Chefin:mailto:chefin@example.org"))
    await import_ics(team.client, team.calendar_id, data)
    [made] = await window(team.client, *NOV)
    read = (await team.client.get(f"/api/events/{made['event_id']}")).json()
    assert read["organizer_email"] == "chefin@example.org"
    assert read["organizer"]["id"] == str(team.moderator.id)


async def test_an_infected_file_is_refused_before_it_is_read(
    team: Team, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub = await ClamdStub().start()
    monkeypatch.setattr(get_settings(), "clamav_address", stub.address)
    try:
        r = await import_file(team.client, team.calendar_id, EICAR)
        assert r.status_code == 422, r.text
        assert r.json()["error"]["code"] == "attachment.rejected_by_scan"
        clean = await import_ics(team.client, team.calendar_id, ics(vevent("a@example.com")))
        assert clean["created"] == 1 and stub.received == 2
    finally:
        await stub.stop()
    assert await _rows(session, team.calendar_id) == 1


async def test_only_the_organiser_changes_visibility_by_import(
    team: Team, make_client: Any, make_user: MakeUser, session: AsyncSession
) -> None:
    await import_ics(team.client, team.calendar_id, ics(vevent("s@example.com", "SUMMARY:A")))
    other = await make_user()
    await SpaceRepository(session).set_member(
        team.space.id, Principal.user(other.id), SpaceRole.MODERATOR
    )
    client = await logged_in(make_client, other)
    hidden = ics(vevent("s@example.com", "SUMMARY:B", "CLASS:PRIVATE"))
    result = await import_ics(client, team.calendar_id, hidden)
    assert result["skipped"] == {"ical.visibility_organiser_only": 1}
    retitled = await import_ics(client, team.calendar_id, ics(vevent("s@example.com", "SUMMARY:B")))
    assert retitled["updated"] == 1
    own = await import_ics(team.client, team.calendar_id, hidden)
    assert own["updated"] == 1
    [shown] = await window(team.viewer_client, *NOV)
    assert shown["redacted"] is True


async def test_an_admins_import_is_audited_once(
    team: Team,
    owner_user: User,
    make_client: Any,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The route's check audits the admin's access to the space; the import's own
    check in its transaction does not again (review M10 task 7b)."""
    calls: list[object] = []
    recorded = access.record_admin_access

    async def counted(*args: Any) -> None:
        calls.append(args[2])
        await recorded(*args)

    monkeypatch.setattr(access, "record_admin_access", counted)
    admin = await logged_in(make_client, owner_user)
    result = await import_ics(admin, team.calendar_id, ics(vevent("adm@example.com")))
    assert result["created"] == 1
    assert calls == [team.space.id]
    entries = await _admin_entries(session, owner_user)
    assert ("space.admin_access", team.space.id) in entries
