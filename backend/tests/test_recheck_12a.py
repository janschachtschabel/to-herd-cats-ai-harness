"""Re-check of the fix wave of M10 task 12a: each test proves one finding (RC12a-n)
and fails until it is fixed."""

from typing import Any

from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_calendar, new_event
from tests.factories_spaces import MakeSpace


async def test_rc12a_1_changing_one_occurrence_leaves_the_series_other_days_busy(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """The form changes one opened occurrence of a series (the scope is chosen only on
    saving). Leaving the whole series out makes its other occurrences free: „Zeit
    finden“ offers tomorrow's occurrence of the same series as a time everyone is
    free. The question can name the occurrence (here `except_occurrence`, the wall
    time in the series' zone, as `occurrence` of `PATCH /api/events/{id}`); then only
    that occurrence is left out."""
    organiser = await make_user()
    client = await logged_in(make_client, organiser)
    team = await make_space("team", members=[(organiser, "moderator")])
    calendar = await new_calendar(client, team.id, "Team")
    series = await new_event(client, calendar["id"], rrule="FREQ=DAILY;COUNT=2")
    body = {
        "people": [str(organiser.id)],
        "start": "2026-11-23T00:00:00Z",
        "end": "2026-11-25T00:00:00Z",
        "except_event": series["id"],
        "except_occurrence": "2026-11-23T10:00:00",
    }
    r = await client.post("/api/calendar/freebusy", json=body)
    assert r.status_code == 200, r.text
    busy = [(b["start"][:16], b["end"][:16]) for b in r.json()["people"][0]["busy"]]
    assert busy == [("2026-11-24T09:00", "2026-11-24T10:00")]
