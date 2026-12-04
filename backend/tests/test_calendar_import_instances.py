"""R7b-1: an occurrence without its series in the file (a detached instance) is read
as one, carried from the parsing child, written as one, and imported onto the stored
series its UID names as that one override, never as the series."""

from collections import Counter
from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.calendars.ical import reading, transport, writing
from app.modules.calendars.ical.drafts import Content, ExportEvent, InstanceDraft
from app.modules.calendars.import_instances import named_wall
from app.modules.calendars.recurrence import Series
from app.modules.spaces.repository import SpaceRepository
from tests.factories import MakeUser
from tests.factories_calendar import logged_in, new_event, window
from tests.factories_ical import ics, import_ics, vevent
from tests.factories_spaces import MakeSpace
from tests.test_review_7b import MOVED, NOV, SERIES, _team

WEEKLY = Series(
    datetime(2026, 3, 22, 2, 30), timedelta(hours=1), "Europe/Berlin", False, "FREQ=WEEKLY"
)
DAYS = Series(datetime(2026, 11, 23), timedelta(days=1), None, True, "FREQ=DAILY;COUNT=5")
NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


def test_the_occurrence_named_is_read_in_the_series_form() -> None:
    spend: list[int] = []
    # 29 March 2026, 02:30 lies in Berlin's clock gap: the instant names it
    assert named_wall(WEEKLY, datetime(2026, 3, 29, 1, 30, tzinfo=UTC), spend.append) == datetime(
        2026, 3, 29, 2, 30
    )
    assert named_wall(WEEKLY, datetime(2026, 4, 5, 2, 30), spend.append) == datetime(
        2026, 4, 5, 2, 30
    )
    assert named_wall(WEEKLY, date(2026, 4, 5), spend.append) == datetime(2026, 4, 5, 2, 30)
    assert named_wall(WEEKLY, datetime(2026, 4, 6, 2, 30), spend.append) is None
    assert named_wall(DAYS, date(2026, 11, 25), spend.append) == datetime(2026, 11, 25)
    assert named_wall(DAYS, date(2026, 11, 28), spend.append) is None  # beyond COUNT
    deleted = Series(
        DAYS.start, DAYS.duration, None, True, DAYS.rrule, exdates=(datetime(2026, 11, 25),)
    )
    assert named_wall(deleted, date(2026, 11, 25), spend.append) is None
    assert sum(spend) > 0


@pytest.mark.parametrize(
    "named", [date(2026, 11, 30), datetime(2026, 11, 30, 9), datetime(2026, 11, 30, 8, tzinfo=UTC)]
)
def test_an_instance_crosses_from_the_child(named: date | datetime) -> None:
    own = Series(datetime(2026, 11, 30, 14), timedelta(hours=1), "Europe/Berlin", False)
    instance = InstanceDraft("u@x", named, own, Content(title="Allein"), "o@x.org", (15,))
    parsed = reading.Parsed([instance], Counter({"ical.text_cut": 1}))
    assert transport.load(transport.dump(parsed)) == parsed


def test_an_instance_is_written_with_its_series_zone() -> None:
    own = Series(datetime(2026, 11, 30, 8), timedelta(hours=1), "America/New_York", False)
    berlin = Series(
        datetime(2026, 11, 23, 10), timedelta(hours=1), "Europe/Berlin", False, "FREQ=WEEKLY"
    )
    event = ExportEvent(
        "u@x",
        own,
        Content(title="Allein"),
        NOW,
        instance_of=berlin,
        recurrence_id=datetime(2026, 11, 30, 10),
    )
    text = writing.event_ics(event, now=NOW).decode().replace("\r\n ", "")
    assert "RECURRENCE-ID;TZID=Europe/Berlin:20261130T100000" in text
    assert "TZID:Europe/Berlin" in text and "TZID:America/New_York" in text
    with pytest.raises(ValueError):
        ExportEvent("u@x", own, Content(), NOW, instance_of=berlin)


async def test_an_instance_alone_overrides_its_stored_series(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    await import_ics(client, calendar_id, ics(SERIES))
    result = await import_ics(client, calendar_id, ics(MOVED))
    assert (result["updated"], result["created"], result["skipped"]) == (1, 0, {}), result
    shown = [(o["title"], o["start"]) for o in await window(client, *NOV)]
    assert shown == [
        ("Jour fixe", "2026-11-23T08:00:00Z"),
        ("Jour fixe (verschoben)", "2026-11-30T13:00:00Z"),
        ("Jour fixe", "2026-12-07T08:00:00Z"),
    ]
    again = await import_ics(client, calendar_id, ics(MOVED))
    assert again["unchanged"] == 1, again


async def test_an_instance_needs_its_series_and_one_of_its_occurrences(
    make_client: Any, make_user: MakeUser, make_space: MakeSpace
) -> None:
    client, _, calendar_id, _, _, _ = await _team(make_client, make_user, make_space)
    alone = await import_ics(client, calendar_id, ics(MOVED))
    assert alone["skipped"] == {"ical.override_orphaned": 1} and alone["created"] == 0
    await import_ics(client, calendar_id, ics(SERIES))
    stray = MOVED.replace("20261130T090000", "20261201T090000")
    assert (await import_ics(client, calendar_id, ics(stray)))["skipped"] == {
        "ical.override_unmatched": 1
    }
    single = await new_event(client, calendar_id)
    onto_single = vevent(single["uid"], "RECURRENCE-ID;TZID=Europe/Berlin:20261123T100000")
    assert (await import_ics(client, calendar_id, ics(onto_single)))["skipped"] == {
        "ical.override_unmatched": 1
    }
    assert len(await window(client, *NOV)) == 4


async def test_only_the_organiser_hides_an_occurrence_alone(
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
    result = await import_ics(other_client, calendar_id, ics(hidden))
    assert result["skipped"] == {"ical.visibility_organiser_only": 1}, result
    assert all(not o["redacted"] for o in await window(viewer, *NOV))
