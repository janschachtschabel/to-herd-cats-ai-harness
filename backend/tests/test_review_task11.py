"""Review of M10 task 11 (R11-6): "this and the following" moved to another day.

The dialog cannot move a counted series' following part to another weekday: without a
rule the part keeps the old weekday written out (`series_cut.explicit_rule` reads it
from the old start, before the move), and a rule the change names starts the count
again (by contract; plan decision I5 wants the total kept)."""

from datetime import datetime
from typing import Any

from tests.factories import MakeUser
from tests.factories_calendar import window
from tests.factories_spaces import MakeSpace
from tests.test_event_series import _calendar, _ok, _weekly
from tests.test_event_writes import patch

SPAN = ("2026-11-16T00:00:00Z", "2027-06-30T00:00:00Z")
FOURTH = {"scope": "following", "occurrence": "2026-12-14T09:00:00"}
TUESDAY = {"starts_at": "2026-12-15T09:00:00+01:00", "ends_at": "2026-12-15T10:00:00+01:00"}


def _weekdays(items: list[dict[str, Any]]) -> list[int]:
    return [datetime.fromisoformat(o["start"]).weekday() for o in items]


async def test_a_following_part_moved_to_another_day_repeats_on_that_day(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, calendar_id = await _calendar(make_client, make_user, make_space)
    made = await _weekly(client, calendar_id, "FREQ=WEEKLY;COUNT=10")  # Mondays
    new = _ok(await patch(client, made, **TUESDAY, query=FOURTH))["event"]
    assert new["starts_at"] == "2026-12-15T08:00:00Z"
    days = _weekdays(await window(client, *SPAN))
    # three Mondays stay, the seven from the fourth on are Tuesdays: ten in all
    assert days == [0] * 3 + [1] * 7
    assert new["rrule"] == "FREQ=WEEKLY;COUNT=7;BYDAY=TU"
