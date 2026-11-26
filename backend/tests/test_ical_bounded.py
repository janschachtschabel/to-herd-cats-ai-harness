"""Reading a file in a child process under hard limits (plan M10 task 7b; re-check M10
Task 7a, defence in depth): `ical_bounded.parse_bounded` gives what `reading.parse`
gives, over `ical.transport` JSON; a child beyond its CPU time or memory, or one whose
answer does not read, is 422 `calendar.import_too_costly` and nothing of it is kept;
the child sees none of the process's settings."""

from pathlib import Path

import pytest

from app.core.errors import ValidationFailed
from app.modules.calendars import ical_bounded, zones
from app.modules.calendars.ical import reading, transport
from tests.factories_ical import ics, vevent
from tests.support import ical_hostile, ical_hostile_caps

DATA = Path(__file__).parent / "data" / "ical"
SAMPLES = sorted(DATA.glob("*.ics"))
SHAPES = {**ical_hostile.SHAPES, **ical_hostile_caps.SHAPES}


@pytest.mark.parametrize("path", SAMPLES, ids=lambda p: p.stem)
def test_transport_gives_back_what_it_was_given(path: Path) -> None:
    parsed = reading.parse(path.read_bytes(), default_zone="Europe/Berlin", limit=5000)
    assert parsed.events
    assert transport.load(transport.dump(parsed)) == parsed


@pytest.mark.parametrize(
    "answer",
    [
        b"",
        b"[]",
        b'{"events": []}',
        b'{"events": [{"uid": 1}], "problems": {}}',
        b'{"events": [], "problems": {"ical.over_limit": "1"}}',
        b'{"events": [], "problems": {"ical.over_limit": true}}',
    ],
)
def test_transport_refuses_what_it_did_not_write(answer: bytes) -> None:
    with pytest.raises(transport.TransportError):
        transport.load(answer)


def test_the_reader_names_what_it_left_out_and_when_it_cannot() -> None:
    kept = vevent("kept@example.com")
    hourly = vevent("hourly@example.com", "RRULE:FREQ=HOURLY")
    parsed = reading.parse(ics(kept, hourly), default_zone="Europe/Berlin", limit=10)
    assert [e.uid for e in parsed.events] == ["kept@example.com"]
    assert parsed.left_out == {"hourly@example.com"} and not parsed.uid_unknown
    assert transport.load(transport.dump(parsed)) == parsed
    nameless = kept.replace("UID:kept@example.com\r\n", "")
    for unknown in (ics(nameless, hourly), b"<html></html>"):
        assert reading.parse(unknown, default_zone="UTC", limit=10).uid_unknown


def test_transport_checks_each_series_again() -> None:
    parsed = reading.parse((DATA / "google.ics").read_bytes(), default_zone="UTC", limit=5)
    text = transport.dump(parsed).decode()
    broken = text.replace('"tzid":"', '"tzid":"Nowhere/', 1)
    with pytest.raises(transport.TransportError):
        transport.load(broken.encode())


async def test_the_child_gives_what_parse_gives() -> None:
    data = (DATA / "outlook.ics").read_bytes()
    expected = reading.parse(data, default_zone="Europe/Berlin", limit=5000)
    got = await ical_bounded.parse_bounded(
        data, default_zone="Europe/Berlin", limit=5000, cpu_seconds=20
    )
    assert got == expected


async def test_the_child_keeps_to_the_limit_of_events() -> None:
    data = SHAPES["plain_events"](200_000)
    got = await ical_bounded.parse_bounded(data, default_zone="UTC", limit=3, cpu_seconds=20)
    assert len(got.events) == 3
    assert got.problems["ical.over_limit"] > 0
    assert len(got.left_out) == got.problems["ical.over_limit"]  # their UIDs carried back


async def test_a_child_past_its_cpu_time_keeps_nothing() -> None:
    """The heaviest shape at 5 MiB takes seconds; one CPU second ends it."""
    data = SHAPES["sparse_counted_rules_with_a_far_exdate"](5 * 1024 * 1024)
    with pytest.raises(ValidationFailed) as refused:
        await ical_bounded.parse_bounded(data, default_zone="UTC", limit=5000, cpu_seconds=1)
    assert refused.value.code == "calendar.import_too_costly"


async def test_a_child_out_of_memory_keeps_nothing() -> None:
    data = SHAPES["plain_events"](1024 * 1024)
    with pytest.raises(ValidationFailed) as refused:
        await ical_bounded.parse_bounded(
            data, default_zone="UTC", limit=5000, cpu_seconds=20, memory_bytes=64 * 1024 * 1024
        )
    assert refused.value.code == "calendar.import_too_costly"


async def test_an_unknown_zone_is_the_callers_error() -> None:
    with pytest.raises(zones.ZoneUnknown):
        await ical_bounded.parse_bounded(b"", default_zone="Nowhere/Zone", limit=1, cpu_seconds=1)


def test_the_child_gets_no_setting_of_the_process(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HERD_SECRET_KEY", "x" * 40)
    env = ical_bounded._environment()
    assert set(env) == {"PATH", "LC_ALL"}
