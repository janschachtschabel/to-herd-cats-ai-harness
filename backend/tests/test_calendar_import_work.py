"""R7b-3: what an import's checks cost. A row whose stored times are the file's is
not checked again; an endless rule's check is cheap, so a whole file of ordinary
endless series fits one import."""

from typing import Any

from app.modules.calendars import import_rows, importing
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.event_times import check
from app.modules.calendars.ical import reading
from app.modules.calendars.series_rebase import store_times
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar
from tests.factories_ical import ics, import_ics, vevent
from tests.factories_spaces import MakeSpace

ZONE = "Europe/Berlin"


def _draft(*lines: str) -> Any:
    [draft] = reading.parse(ics(vevent("a@example.com", *lines)), default_zone=ZONE, limit=5).events
    return draft


def test_a_row_the_file_leaves_as_it_was_costs_its_row_work_alone() -> None:
    draft = _draft("RRULE:FREQ=MONTHLY;BYDAY=-1FR", "EXDATE;TZID=Europe/Berlin:20261127T100000")
    row = CalendarEvent()
    store_times(row, check(import_rows.times_of(draft.series), ZONE))
    spent: list[int] = []
    planned = import_rows.plan(draft, ZONE, spent.append, import_rows.stored_times({None: row}))
    assert spent == [import_rows.ROW_WORK]
    assert planned.series.rrule == row.rrule and planned.series.series == draft.series
    moved = _draft("RRULE:FREQ=MONTHLY;BYDAY=-2FR")
    spent.clear()
    import_rows.plan(moved, ZONE, spent.append, import_rows.stored_times({None: row}))
    assert sum(spent) > import_rows.ROW_WORK  # times that changed are checked


async def test_five_thousand_endless_yearly_series_import_whole(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """Birthdays: 5,000 endless yearly series are one file (`MAX_EVENTS`) and one import
    within `IMPORT_WORK`, nothing `ical.over_budget`; importing it again leaves them."""
    author = await make_user()
    space = await make_space("team", members=[(author, "moderator")])
    client = await logged_in(make_client, author)
    calendar = await new_calendar(client, space.id, "Geburtstage")
    events = [
        vevent(f"b{n}@example.com", f"SUMMARY:Geburtstag {n}", "RRULE:FREQ=YEARLY")
        for n in range(importing.MAX_EVENTS)
    ]
    first = await import_ics(client, calendar["id"], ics(*events))
    assert first["created"] == importing.MAX_EVENTS, first
    assert first["skipped"] == {}
    again = await import_ics(client, calendar["id"], ics(*events))
    assert again["unchanged"] == importing.MAX_EVENTS and again["skipped"] == {}, again
