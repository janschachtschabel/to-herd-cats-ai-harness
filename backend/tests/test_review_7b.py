"""Review of M10 task 7b: defects of the iCalendar import and export, each proven."""

from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.calendars import exporting, import_rows, importing, transfer_repository
from app.modules.calendars.ical import reading
from app.modules.spaces.repository import SpaceRepository
from app.modules.users.models import User
from tests.factories import MakeUser, login
from tests.factories_calendar import actor_of, logged_in, new_calendar, new_event, window
from tests.factories_ical import ics, import_file, import_ics, vevent
from tests.factories_invitations import invite, person
from tests.factories_reminders import remind
from tests.factories_spaces import MakeSpace
from tests.test_event_writes import patch

NOV = ("2026-11-16T00:00:00Z", "2026-12-31T00:00:00Z")
SERIES = vevent(
    "serie@example.com", "SUMMARY:Jour fixe", "RRULE:FREQ=WEEKLY;COUNT=3", start="20261123T090000"
)
MOVED = vevent(
    "serie@example.com",
    "SUMMARY:Jour fixe (verschoben)",
    "RECURRENCE-ID;TZID=Europe/Berlin:20261130T090000",
    start="20261130T140000",
)


async def _team(make_client: Any, make_user: MakeUser, make_space: MakeSpace) -> Any:
    author, viewer = await make_user(), await make_user()
    space = await make_space("team", members=[(author, "moderator"), (viewer, "viewer")])
    client = await logged_in(make_client, author)
    calendar = await new_calendar(client, space.id, "Team")
    return client, await logged_in(make_client, viewer), calendar["id"], space, author, viewer


async def test_an_override_exported_alone_names_its_occurrence(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """RFC 5545 3.8.4.4: a VEVENT under a series' UID without RECURRENCE-ID is the
    series itself; whoever takes the file in replaces the whole series by one event."""
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    made = await new_event(client, calendar_id, rrule="FREQ=WEEKLY;COUNT=3")
    override = (
        await patch(
            client,
            made,
            title="Einzeln",
            query={"scope": "this", "occurrence": "2026-11-30T10:00:00"},
        )
    ).json()["event"]
    guest = await make_user()
    await invite(client, override, person(guest))
    guest_client = await logged_in(make_client, guest)
    r = await guest_client.get(f"/api/events/{override['id']}.ics")
    assert r.status_code == 200, r.text
    text = r.text.replace("\r\n ", "")
    assert text.count("BEGIN:VEVENT") == 1 and "SUMMARY:Einzeln" in text
    assert f"UID:{made['uid']}" in text
    assert "RECURRENCE-ID;TZID=Europe/Berlin:20261130T100000" in text


async def test_an_imported_override_keeps_the_reminders_others_set_on_the_series(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, viewer, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    await import_ics(client, calendar_id, ics(SERIES))
    series_id = (await window(client, *NOV))[0]["event_id"]
    await remind(viewer, series_id, 30)
    result = await import_ics(client, calendar_id, ics(SERIES, MOVED))
    assert result["updated"] == 1
    moved = next(o for o in await window(viewer, *NOV) if o["event_id"] != series_id)
    held = await viewer.get(f"/api/events/{moved['event_id']}/reminders")
    assert held.json()["minutes"] == [30]


async def test_a_non_organiser_cannot_hide_an_occurrence_by_import(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace, session: AsyncSession
) -> None:
    client, viewer, calendar_id, space, _, _ = await _team(make_client, make_user, make_space)
    await import_ics(client, calendar_id, ics(SERIES))
    other = await make_user()
    await SpaceRepository(session).set_member(
        space.id, Principal.user(other.id), SpaceRole.MODERATOR
    )
    other_client = await logged_in(make_client, other)
    hidden = MOVED.replace("SUMMARY:", "CLASS:PRIVATE\r\nSUMMARY:")
    result = await import_ics(other_client, calendar_id, ics(SERIES, hidden))
    assert result["skipped"] == {"ical.visibility_organiser_only": 1}, result
    assert all(not o["redacted"] for o in await window(viewer, *NOV))


async def test_addresses_that_differ_only_by_case_folding_do_not_fail_the_import(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    data = ics(
        vevent(
            "a@example.com",
            "ATTENDEE:mailto:İ@example.org",
            "ATTENDEE:mailto:i@example.org",
        ),
        vevent("b@example.com", "SUMMARY:B"),
    )
    r = await import_file(client, calendar_id, data)
    assert r.status_code == 200, r.text


async def test_an_override_made_in_the_app_keeps_the_outside_organiser(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    data = ics(SERIES.replace("SUMMARY", "ORGANIZER:mailto:chefin@example.org\r\nSUMMARY"))
    await import_ics(client, calendar_id, data)
    series_id = (await window(client, *NOV))[0]["event_id"]
    series = (await client.get(f"/api/events/{series_id}")).json()
    assert series["organizer_email"] == "chefin@example.org"
    override = (
        await patch(
            client,
            series,
            title="Einzeln",
            query={"scope": "this", "occurrence": "2026-11-30T09:00:00"},
        )
    ).json()["event"]
    assert override["organizer_email"] == "chefin@example.org"


async def test_the_export_holds_no_connection_while_a_reader_waits(
    real_db: Any, make_real_client: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A reader takes the body as slowly as she likes: between two chunks the stream
    must hold no transaction (and so no pooled connection), or a few slow downloads
    use up the pool for everyone."""
    client = await make_real_client(csrf=True)
    await login(client, real_db.member_email)
    [mine] = (await client.get("/api/calendars")).json()["items"]
    for n in range(3):
        await new_event(client, mine["id"], title=f"Termin {n}")
    monkeypatch.setattr(transfer_repository, "EXPORT_PAGE", 2)
    async with real_db.database.session_factory() as session:
        user = (await session.scalars(select(User).where(User.email == real_db.member_email))).one()
        actor = await actor_of(session, user)
        export = await exporting.prepare_calendar(session, actor, mine["id"], get_settings())
        await session.commit()
        chunks = exporting.calendar_chunks(session, actor, export, datetime.now(UTC))
        try:
            assert (await anext(chunks)).startswith(b"BEGIN:VCALENDAR")
            assert b"BEGIN:VEVENT" in await anext(chunks)
            assert not session.in_transaction()
        finally:
            await chunks.aclose()


@pytest.mark.parametrize("rule", ["FREQ=WEEKLY", "FREQ=YEARLY"])
def test_five_thousand_ordinary_series_fit_one_import(rule: str) -> None:
    """Decision 10 takes 5,000 events per import. The work budget must hold as many
    ordinary endless series (a weekly meeting, a birthday): what it charges for one,
    times 5,000, is what the import spends before it counts the rest as
    `ical.over_budget` (and a second import charges the same events again first)."""
    file = ics(vevent("a@example.com", f"RRULE:{rule}"))
    [draft] = reading.parse(file, default_zone="Europe/Berlin", limit=5).events
    spent = 0

    def spend(work: int) -> None:
        nonlocal spent
        spent += work

    import_rows.plan(draft, "Europe/Berlin", spend)
    assert spent * importing.MAX_EVENTS <= importing.IMPORT_WORK
