"""Second re-check of the M10b fix wave (the CalDAV merge): new findings, each proven
by a failing test."""

import os
import time

from app.modules.calendars.sync.caldav import merge
from app.modules.calendars.sync.caldav.merge_lines import parse

OURS = (
    b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:herd\r\n"
    b"BEGIN:VEVENT\r\nUID:a\r\nDTSTART:20270104T100000Z\r\nSUMMARY:Neu\r\n"
    b"TRANSP:TRANSPARENT\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
)


def test_rc2_1_a_long_line_is_merged_in_time_that_grows_with_its_length() -> None:
    """RC2-M10b-1: `merge_lines._fold` cuts a line by slicing the rest off again and
    again, so its cost grows with the square of the line's length. A member whose text
    is not kept (over 256 KiB: an inline attachment) is read whole before a push, up to
    8 MiB, and merged on the worker's event loop: one line of 8 MiB holds the loop for
    about half a minute (4 MiB: several seconds; a linear fold needs a fraction of
    one).

    The fold's cost is in slicing, which no count of ours sees, so the time is checked
    only on request (`HERD_TEST_CALENDAR_WALL=1`, as `HERD_TEST_ICAL_WALL`; plan rule
    M14, review M10c-C-1); by default the merge runs and keeps the line whole."""
    line = "ATTACH;ENCODING=BASE64;VALUE=BINARY:" + "A" * (4 * 1024 * 1024)
    base = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\n"
        "BEGIN:VEVENT\r\nUID:a\r\nDTSTART:20270104T100000Z\r\nSUMMARY:Alt\r\n"
        f"{line}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    began = time.perf_counter()
    written = merge.merged(base, OURS, own=False)
    took = time.perf_counter() - began
    assert written.replace(b"\r\n ", b"").count(b"A" * (4 * 1024 * 1024)) == 1
    if os.environ.get("HERD_TEST_CALENDAR_WALL"):
        assert took < 2.0, took


def test_rc2_2_a_held_event_whose_zone_has_no_known_name_gets_no_second_override() -> None:
    """RC2-M10b-2: the server names its zone by a name of its own (a VTIMEZONE in the
    file, which the reader resolves; the merge knows zones by name alone). Where she
    organises, such an override refuses the merge (`Unmergeable`). Where she does not
    (`own` false), the base's override is kept under its text and ours, the same
    occurrence, counts as one the base lacks: it is added, so the resource written
    holds two VEVENTs for one occurrence, and the base's keeps its old TRANSP."""
    base = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:x\r\n"
        "BEGIN:VTIMEZONE\r\nTZID:Customized Time Zone\r\nEND:VTIMEZONE\r\n"
        "BEGIN:VEVENT\r\nUID:a\r\nDTSTART;TZID=Customized Time Zone:20270104T100000\r\n"
        "RRULE:FREQ=DAILY\r\nSUMMARY:Serie\r\nEND:VEVENT\r\n"
        "BEGIN:VEVENT\r\nUID:a\r\nRECURRENCE-ID;TZID=Customized Time Zone:20270105T100000\r\n"
        "DTSTART;TZID=Customized Time Zone:20270105T110000\r\nSUMMARY:Ausnahme\r\n"
        "END:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    ours = (
        b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:herd\r\n"
        b"BEGIN:VEVENT\r\nUID:a\r\nDTSTART;TZID=Europe/Berlin:20270104T100000\r\n"
        b"RRULE:FREQ=DAILY\r\nSUMMARY:Serie\r\nTRANSP:TRANSPARENT\r\nEND:VEVENT\r\n"
        b"BEGIN:VEVENT\r\nUID:a\r\nRECURRENCE-ID;TZID=Europe/Berlin:20270105T100000\r\n"
        b"DTSTART;TZID=Europe/Berlin:20270105T110000\r\nSUMMARY:Ausnahme\r\n"
        b"TRANSP:TRANSPARENT\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    try:
        written = merge.merged(base, ours, own=False)
    except merge.Unmergeable:
        return  # refusing, as where she organises, is a fix too
    events = [c for c in parse(written.decode()).children if c.name == "VEVENT"]
    assert len(events) == 2  # the series and its one override
