"""Google's event ids (plan M10 decision 14, I13, task 14): ours are the event's id in
hex and its generation, characters of base32hex only; an occurrence of a series is
written to its instance, `<series id>_<original start in UTC>`."""

import uuid
from datetime import UTC, date, datetime, timedelta, timezone

import pytest

from app.modules.calendars.sync.google import ids
from app.modules.calendars.sync.models import CalendarEventLink

BASE32HEX = set("0123456789abcdefghijklmnopqrstuv")


def test_an_event_id_is_hex_and_generation_in_base32hex() -> None:
    event = uuid.UUID("0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0")
    assert ids.event_id(event, 0) == "0f1e2d3c4b5a69788796a5b4c3d2e1f00"
    assert ids.event_id(event, 12) == "0f1e2d3c4b5a69788796a5b4c3d2e1f012"
    for generation in (0, 7, 123):
        made = ids.event_id(event, generation)
        assert set(made) <= BASE32HEX and 5 <= len(made) <= 1024
        assert made == CalendarEventLink.remote_id_for(event, generation)  # one rule
    with pytest.raises(ValueError):
        ids.event_id(event, -1)


def test_an_instance_id_names_the_original_start_in_utc() -> None:
    berlin = timezone(timedelta(hours=1))
    start = datetime(2026, 12, 3, 10, 0, tzinfo=berlin)
    assert ids.instance_id("abc0", start) == "abc0_20261203T090000Z"
    assert ids.instance_id("abc0", datetime(2026, 12, 3, 9, tzinfo=UTC)) == "abc0_20261203T090000Z"
    assert ids.instance_id("abc0", date(2026, 12, 3)) == "abc0_20261203"
    with pytest.raises(ValueError):
        ids.instance_id("abc0", datetime(2026, 12, 3, 9))  # a wall time names no instant
