"""Review M10b-B-2 and its re-check: what a CalDAV push writes over a resource it read
keeps what we do not model, sends the attendees it adds with `SCHEDULE-AGENT=CLIENT`
(the server's lines stay as they were), writes only TRANSP where she does not organise
it, matches overrides by their occurrence and folds its lines; a copy goes whole with
its mark (`caldav/merge.py`, pure)."""

import pytest

from app.modules.calendars.sync.caldav import merge, merge_lines

BASE = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Other//EN\r\nX-WR-CALNAME:Dort\r\n"
    "METHOD:REQUEST\r\n"
    "BEGIN:VEVENT\r\nUID:u1\r\nDTSTAMP:20261101T000000Z\r\nDTSTART:20261201T100000Z\r\n"
    "DTEND:20261201T110000Z\r\nSUMMARY:Alt\r\nCREATED:20261001T000000Z\r\n"
    "URL:https://example.org/e\r\nCATEGORIES:Arbeit\r\nX-OTHER-APP:keep\r\n"
    'ORGANIZER;CN="Ich":mailto:me@example.org\r\n'
    "ATTENDEE;CN=Anna;PARTSTAT=ACCEPTED;ROLE=CHAIR:mailto:anna@example.org\r\n"
    "ATTENDEE;PARTSTAT=DECLINED:mailto:bert@example.org\r\n"
    "BEGIN:VALARM\r\nACTION:DISPLAY\r\nTRIGGER:-PT15M\r\nEND:VALARM\r\n"
    "END:VEVENT\r\n"
    "BEGIN:VEVENT\r\nUID:u1\r\nRECURRENCE-ID:20261208T100000Z\r\nDTSTART:20261208T120000Z\r\n"
    "DTEND:20261208T130000Z\r\nX-KEPT-ON-OVERRIDE:1\r\nEND:VEVENT\r\n"
    "END:VCALENDAR\r\n"
)
OURS = (
    b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//to-herd-cats-ai//EN\r\n"
    b"BEGIN:VEVENT\r\nUID:u1\r\nDTSTAMP:20261202T000000Z\r\nDTSTART:20261201T100000Z\r\n"
    b"DTEND:20261201T120000Z\r\nSUMMARY:Neu\r\n"
    b"ORGANIZER:mailto:me@example.org\r\n"
    b"ATTENDEE;PARTSTAT=NEEDS-ACTION:mailto:ANNA@example.org\r\n"
    b"ATTENDEE;PARTSTAT=NEEDS-ACTION:mailto:cara@example.org\r\n"
    b"END:VEVENT\r\n"
    b"BEGIN:VEVENT\r\nUID:u1\r\nRECURRENCE-ID:20261208T100000Z\r\nDTSTART:20261208T140000Z\r\n"
    b"DTEND:20261208T150000Z\r\nEND:VEVENT\r\n"
    b"END:VCALENDAR\r\n"
)


def lines(data: bytes) -> list[str]:
    return data.decode().replace("\r\n ", "").split("\r\n")


def vevent(out: list[str], marker: str) -> list[str]:
    """The VEVENT of `out` that holds the line `marker`."""
    at = out.index(marker)
    start = max(i for i in range(at) if out[i] == "BEGIN:VEVENT")
    return out[start : out.index("END:VEVENT", at)]


def test_unmodelled_properties_of_the_base_stay_and_ours_win_what_we_model() -> None:
    out = lines(merge.merged(BASE, OURS, own=True))
    for kept in (
        "CREATED:20261001T000000Z",
        "URL:https://example.org/e",
        "CATEGORIES:Arbeit",
        "X-OTHER-APP:keep",
        "X-WR-CALNAME:Dort",
        "X-KEPT-ON-OVERRIDE:1",
        'ORGANIZER;CN="Ich":mailto:me@example.org',
    ):
        assert kept in out
    assert "SUMMARY:Neu" in out and "SUMMARY:Alt" not in out
    assert "DTEND:20261201T120000Z" in out and "DTSTART:20261208T140000Z" in out
    assert "PRODID:-//to-herd-cats-ai//EN" in out and "METHOD:REQUEST" not in out
    assert "TRIGGER:-PT15M" in out  # no alarm of ours: the base's stays


def test_where_she_organises_attendees_are_ours_with_the_bases_lines_kept() -> None:
    out = [line for line in lines(merge.merged(BASE, OURS, own=True)) if line.startswith("ATT")]
    assert out == [
        "ATTENDEE;CN=Anna;PARTSTAT=ACCEPTED;ROLE=CHAIR:mailto:anna@example.org",
        "ATTENDEE;PARTSTAT=NEEDS-ACTION;SCHEDULE-AGENT=CLIENT:mailto:cara@example.org",
    ]  # anna as the server wrote her (its scheduling stays); bert we no longer send: gone


def test_organised_elsewhere_the_base_stays_whole_but_for_transp() -> None:
    ours = OURS.replace(b"SUMMARY:Neu\r\n", b"SUMMARY:Neu\r\nTRANSP:TRANSPARENT\r\n")
    out = lines(merge.merged(BASE, ours, own=False))
    assert [line for line in out if line.startswith("ATT")] == [
        "ATTENDEE;CN=Anna;PARTSTAT=ACCEPTED;ROLE=CHAIR:mailto:anna@example.org",
        "ATTENDEE;PARTSTAT=DECLINED:mailto:bert@example.org",
    ]  # every base attendee as it was, none of ours
    assert "SUMMARY:Alt" in out and "SUMMARY:Neu" not in out
    assert "DTEND:20261201T110000Z" in out and "DTSTART:20261208T120000Z" in out
    assert "METHOD:REQUEST" in out and "PRODID:-//Other//EN" in out
    assert out.count("TRANSP:TRANSPARENT") == 1  # the master's, the one we send there


def test_organised_elsewhere_an_occurrence_made_here_is_the_series_at_our_times() -> None:
    ours = OURS.replace(b"RECURRENCE-ID:20261208T100000Z", b"RECURRENCE-ID:20261215T100000Z")
    ours = ours.replace(
        b"DTEND:20261208T150000Z\r\n", b"DTEND:20261208T150000Z\r\nTRANSP:TRANSPARENT\r\n"
    )
    out = lines(merge.merged(BASE, ours, own=False))
    assert "RECURRENCE-ID:20261208T100000Z" in out and "X-KEPT-ON-OVERRIDE:1" in out
    added = vevent(out, "RECURRENCE-ID:20261215T100000Z")
    assert "SUMMARY:Alt" in added and "TRANSP:TRANSPARENT" in added
    assert "ATTENDEE;PARTSTAT=DECLINED:mailto:bert@example.org" in added
    assert "DTSTART:20261208T140000Z" in added and not any(x.startswith("RRULE") for x in added)
    assert "TRANSP:TRANSPARENT" not in vevent(out, "SUMMARY:Alt")  # the master's busy stays


def test_an_override_the_base_lacks_goes_as_ours_and_one_we_dropped_goes() -> None:
    ours = OURS.replace(b"RECURRENCE-ID:20261208T100000Z", b"RECURRENCE-ID:20261215T100000Z")
    out = lines(merge.merged(BASE, ours, own=True))
    assert "RECURRENCE-ID:20261215T100000Z" in out
    assert "RECURRENCE-ID:20261208T100000Z" not in out and "X-KEPT-ON-OVERRIDE:1" not in out


def test_an_override_named_in_another_form_is_matched_by_its_occurrence() -> None:
    base = BASE.replace(
        "RECURRENCE-ID:20261208T100000Z", "RECURRENCE-ID;TZID=Europe/Berlin:20261208T110000"
    )
    out = lines(merge.merged(base, OURS, own=True))
    assert "X-KEPT-ON-OVERRIDE:1" in out and "DTSTART:20261208T140000Z" in out
    assert "RECURRENCE-ID:20261208T100000Z" in out  # ours, once
    assert sum(line.startswith("RECURRENCE-ID") for line in out) == 1


def test_a_base_override_in_a_zone_unknown_by_name_that_matches_none_is_unmergeable() -> None:
    base = BASE.replace(
        "RECURRENCE-ID:20261208T100000Z", "RECURRENCE-ID;TZID=Irgendwo:20261208T110000"
    )
    with pytest.raises(merge.Unmergeable):
        merge.merged(base, OURS, own=True)


def test_the_bases_own_time_zones_stay_beside_ours() -> None:
    base = BASE.replace(
        "METHOD:REQUEST\r\n",
        "METHOD:REQUEST\r\nBEGIN:VTIMEZONE\r\nTZID:Eigen\r\nEND:VTIMEZONE\r\n",
    )
    assert "TZID:Eigen" in lines(merge.merged(base, OURS, own=True))


def test_schedule_agent_replaces_another_value_and_keeps_quoted_colons() -> None:
    line = 'ATTENDEE;CN="A: B";SCHEDULE-AGENT=SERVER:mailto:a@example.org'
    assert merge.scheduled_by_client(line) == (
        'ATTENDEE;CN="A: B";SCHEDULE-AGENT=CLIENT:mailto:a@example.org'
    )


def test_lines_fold_at_75_octets_never_inside_a_character() -> None:
    ours = OURS.replace(b"SUMMARY:Neu", ("SUMMARY:" + "ä" * 100).encode())
    data = merge.whole(ours)
    for raw in data.split(b"\r\n"):
        assert len(raw) <= 75
        raw.decode()  # each line is whole UTF-8
    assert "SUMMARY:" + "ä" * 100 in lines(data)


def test_a_copy_goes_whole_with_its_mark_and_the_mark_reads_back() -> None:
    mark = "0123456789abcdefghijklmnopqrstuv"
    data = merge.whole(OURS, mark=mark)
    assert merge.copy_mark(data) == mark
    assert merge.copy_mark(OURS) is None
    assert all(
        "SCHEDULE-AGENT=CLIENT" in line for line in lines(data) if line.startswith("ATTENDEE")
    )


@pytest.mark.parametrize(
    "text",
    [
        "BEGIN:VEVENT\r\nEND:VEVENT\r\n",
        "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nEND:VCALENDAR\r\n",
        "BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\nBEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n",
        "BEGIN:VCALENDAR\r\n" + "BEGIN:X\r\n" * 8 + "END:X\r\n" * 8 + "END:VCALENDAR\r\n",
    ],
)
def test_a_text_that_does_not_take_apart_is_unmergeable(text: str) -> None:
    with pytest.raises(merge.Unmergeable):
        merge.merged(text, OURS, own=True)


def test_a_text_beyond_the_merges_own_bounds_is_unmergeable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-check RC2-M10b-1: the merge has bounds of its own (lines and bytes)."""
    monkeypatch.setattr(merge_lines, "MAX_LINES", BASE.count("\n") - 1)
    with pytest.raises(merge.Unmergeable):
        merge.merged(BASE, OURS, own=False)
    monkeypatch.setattr(merge_lines, "MAX_LINES", 100_000)
    monkeypatch.setattr(merge_lines, "MAX_BYTES", len(BASE) - 1)
    with pytest.raises(merge.Unmergeable):
        merge.merged(BASE, OURS, own=True)


def test_a_long_line_folds_whole_at_75_octets() -> None:
    line = "X-LANG:" + "äb" * 50_000
    data = merge_lines.dump(merge_lines.Part("VCALENDAR", [line]))
    assert all(len(raw) <= 75 for raw in data.split(b"\r\n"))
    assert line in lines(data)
