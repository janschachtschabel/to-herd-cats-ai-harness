"""The fixes of the review of M10 task 7b (iCalendar import and export), beside the
proving tests of `test_review_7b.py`."""

from typing import Any

from tests.factories import MakeUser
from tests.factories_calendar import window
from tests.factories_ical import ics, import_ics
from tests.factories_spaces import MakeSpace
from tests.test_event_writes import patch
from tests.test_review_7b import NOV, SERIES, _team


async def test_a_part_split_off_in_the_app_keeps_the_outside_organiser(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    """R7b-6: "dieser und folgende" makes a new series; it keeps the file's organiser."""
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    data = ics(SERIES.replace("SUMMARY", "ORGANIZER:mailto:chefin@example.org\r\nSUMMARY"))
    await import_ics(client, calendar_id, data)
    series_id = (await window(client, *NOV))[0]["event_id"]
    series = (await client.get(f"/api/events/{series_id}")).json()
    r = await patch(
        client,
        series,
        title="Ab jetzt",
        query={"scope": "following", "occurrence": "2026-11-30T09:00:00"},
    )
    assert r.status_code == 200, r.text
    parts = {o["event_id"] for o in await window(client, *NOV)} - {series_id}
    [part] = parts
    split = (await client.get(f"/api/events/{part}")).json()
    assert split["title"] == "Ab jetzt" and split["organizer_email"] == "chefin@example.org"
