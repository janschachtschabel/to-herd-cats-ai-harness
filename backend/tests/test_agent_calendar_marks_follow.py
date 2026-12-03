"""M10c-A-1/A-4: the AI mark (`created_by_run_id`) and the hold (`copy_out`, I18) follow
a series' content into every row made from it: an override, the part a split makes and
an override an import writes onto the stored series. A person's change still frees the
rows it wrote."""

import uuid

from sqlalchemy import select

from app.modules.calendars.event_models import CalendarEvent
from tests.factories_agents import Bench
from tests.factories_ical import ics, import_ics, vevent
from tests.factories_spaces import MakeSpace
from tests.test_review_m10c_a import _held_back_series, _row


async def test_an_imported_override_of_a_held_back_series_keeps_its_mark_and_hold(
    bench: Bench, make_space: MakeSpace
) -> None:
    event_id = await _held_back_series(bench, make_space)
    series = await _row(bench, event_id)
    assert series.created_by_run_id is not None
    instance = vevent(
        series.uid,
        "RECURRENCE-ID;TZID=Europe/Berlin:20261209T090000",
        "SUMMARY:Vertraulich, verschoben",
        start="20261209T110000",
    )
    result = await import_ics(bench.people.alice, series.calendar_id, ics(instance))
    assert result["updated"] + result["created"] >= 1, result
    override = await bench.session.scalar(
        select(CalendarEvent)
        .where(CalendarEvent.series_id == uuid.UUID(str(event_id)))
        .execution_options(populate_existing=True)
    )
    assert override is not None
    assert override.created_by_run_id == series.created_by_run_id
    assert override.copy_out is False


async def test_a_persons_change_of_one_occurrence_frees_the_override_it_wrote(
    bench: Bench, make_space: MakeSpace
) -> None:
    event_id = await _held_back_series(bench, make_space)
    alice = bench.people.alice
    shown = (await alice.get(f"/api/events/{event_id}")).json()
    r = await alice.patch(
        f"/api/events/{event_id}",
        params={"scope": "this", "occurrence": "2026-12-08T09:00:00"},
        json={"version": shown["version"], "location": "Raum 2"},
    )
    assert r.status_code == 200, r.text
    override = await _row(bench, r.json()["event"]["id"])
    assert override.copy_out is True  # a person's write frees what it wrote (R19-1)
    assert override.created_by_run_id is not None  # still the run's event
