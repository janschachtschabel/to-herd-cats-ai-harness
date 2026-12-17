"""The two small readers of IMAP answers (plan M11 Task 9b, decision 13): pure, bounded,
every hostile form `mail.protocol` (review focus 3)."""

from datetime import UTC, date, datetime

import pytest

from app.modules.mail.provider import MailFailed
from app.modules.mail.wire import imap_lines
from app.modules.mail.wire.imap_folders import special_use
from app.modules.mail.wire.imap_lines import entries, fetch_prefix

HEAD = b"BODY[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID CONTENT-TYPE)]<0> {12}"
LINE = (
    b"7 (UID 42 FLAGS (\\Seen $Forwarded) RFC822.SIZE 2048 "
    b'INTERNALDATE "17-Jul-2026 02:44:25 -0700" ' + HEAD + b")"
)


def test_a_fetch_prefix_names_its_four_items_and_the_body() -> None:
    found = fetch_prefix(LINE)
    assert found.uid == 42 and found.size == 2048 and found.body == 12
    assert found.flags == ("\\Seen", "$Forwarded")
    assert found.internal_date == datetime(2026, 7, 17, 9, 44, 25, tzinfo=UTC)


def test_the_items_come_in_any_order_and_the_body_may_be_inline() -> None:
    found = fetch_prefix(b'1 (BODY[] "a \\"b\\"" FLAGS () UID 3 RFC822.SIZE 9)')
    assert (found.uid, found.flags, found.size, found.body) == (3, (), 9, b'a "b"')
    assert fetch_prefix(b"1 (UID 3 BODY[] NIL)").body == b""
    assert fetch_prefix(b'1 (UID 3 INTERNALDATE " 1-Jan-2026 00:00:00 +0000")').uid == 3


@pytest.mark.parametrize(
    "written",
    [
        b"01-Jan-0001 00:00:00 +2359",
        b"31-Dec-9999 23:59:59 -2359",
        b"31-Dec-1969 23:59:59 +0000",
        b"01-Jan-2400 00:00:00 +0000",
    ],
)
def test_an_arrival_outside_1970_to_2399_is_unknown(written: bytes) -> None:
    """Review R9b-3: never an instant that cannot be told in UTC later."""
    found = fetch_prefix(b'1 (UID 3 INTERNALDATE "' + written + b'")')
    assert found.uid == 3 and found.internal_date is None


def test_an_arrival_is_read_in_utc_up_to_the_edges() -> None:
    for written, instant in (
        (b"01-Jan-1970 00:00:00 +0000", datetime(1970, 1, 1, tzinfo=UTC)),
        (b"31-Dec-2399 23:59:59 +0000", datetime(2399, 12, 31, 23, 59, 59, tzinfo=UTC)),
    ):
        found = fetch_prefix(b'1 (UID 3 INTERNALDATE "' + written + b'")')
        assert found.internal_date == instant and found.internal_date.tzinfo is UTC


HOSTILE_PREFIXES = {
    "too_long": b"1 (UID 3 FLAGS (" + b" ".join([b"\\a"] * 400) + b"))",
    "nested_parens": b"1 (UID 3 FLAGS ((\\Seen)))",
    "deep_nesting": b"1 (" + b"(" * 500 + b")" * 500 + b")",
    "twice_uid": b"1 (UID 3 UID 4)",
    "twice_body": b"1 (UID 3 BODY[] NIL BODY[] NIL)",
    "ten_thousand_flags": b"1 (UID 3 FLAGS (" + b" ".join([b"\\a"] * 10_000) + b"))",
    "twenty_one_flags": b"1 (UID 3 FLAGS (" + b" ".join([b"a"] * 21) + b"))",
    "long_flag": b"1 (UID 3 FLAGS (" + b"a" * 65 + b"))",
    "hundred_digits": b"1 (UID " + b"9" * 100 + b")",
    "uid_beyond_32_bits": b"1 (UID 4294967296)",
    "uid_zero": b"1 (UID 0)",
    "line_break_in_literal": b"1 (UID 3 BODY[] {1\r\n2})",
    "nul": b"1 (UID 3\x00)",
    "eight_bit": b"1 (UID 3 FLAGS (\xc3\xa4))",
    "wrong_date": b'1 (UID 3 INTERNALDATE "30-Feb-2026 00:00:00 +0000")',
    "wrong_month": b'1 (UID 3 INTERNALDATE "01-Foo-2026 00:00:00 +0000")',
    "date_form": b'1 (UID 3 INTERNALDATE "2026-01-01T00:00:00Z")',
    "zone_beyond_a_day": b'1 (UID 3 INTERNALDATE "01-Jan-2026 00:00:00 +9959")',
    "envelope": b"1 (UID 3 ENVELOPE NIL)",
    "bodystructure": b'1 (UID 3 BODYSTRUCTURE ("text" "plain"))',
    "unclosed": b"1 (UID 3",
    "trailing": b"1 (UID 3) x",
    "no_sequence": b"(UID 3)",
    "empty": b"",
}


@pytest.mark.parametrize("form", sorted(HOSTILE_PREFIXES))
def test_a_hostile_fetch_prefix_is_a_protocol_error(form: str) -> None:
    with pytest.raises(MailFailed) as caught:
        fetch_prefix(HOSTILE_PREFIXES[form])
    assert caught.value.code == "mail.protocol"


def test_entries_join_the_line_around_its_literal() -> None:
    data = [
        (b"1 (UID 5 RFC822.SIZE 4 " + b"BODY[] {4}", b"abcd"),
        b" FLAGS (\\Seen))",
        b"2 (FLAGS (\\Seen))",  # an unsolicited change, no literal
        None,
    ]
    found = entries(data)
    assert [(e.prefix.uid, e.body) for e in found] == [(5, b"abcd"), (None, None)]
    assert found[0].prefix.flags == ("\\Seen",)


@pytest.mark.parametrize(
    "data",
    [
        [(b"1 (UID 5 BODY[] {4}", b"abc"), b")"],  # shorter than announced
        [(b"1 (UID 5 BODY[] {4}", b"abcd"), (b" BODY[1] {1}", b"x"), b")"],  # two literals
        [b"1 (UID 5 BODY[] {4})"],  # a literal announced and never read
    ],
)
def test_entries_refuse_a_literal_off_its_line(data: imap_lines.Answer) -> None:
    with pytest.raises(MailFailed):
        entries(data)


def test_special_use_finds_the_sent_folder() -> None:
    lines: imap_lines.Answer = [
        b'(\\HasNoChildren) "/" INBOX',
        b'(\\HasNoChildren \\Drafts) "/" "Entw&APw-rfe"',
        (b'(\\HasNoChildren \\Sent) "/" {9}', b"Sent Mail"),
        b"",
        b'(\\Sent) "/" "Other"',
    ]
    assert special_use(lines).sent == "Sent Mail"
    assert special_use([b'(\\Sent) NIL "Gesendet \\"x\\""']).sent == 'Gesendet "x"'
    assert special_use([b'(\\Noselect \\Sent) "/" Sent', b'(\\SENT) "." Out']).sent == "Out"


HOSTILE_LISTS: dict[str, imap_lines.Answer] = {
    "hundred_thousand_folders": [b'(\\HasNoChildren) "/" "F%d"' % n for n in range(100_000)],
    "line_too_long": [b'(\\Sent) "/" "' + b"a" * 2_000 + b'"'],
    "name_a_mebibyte": [(b'(\\Sent) "/" {1048576}', b"a" * 1_048_576), b""],
}


@pytest.mark.parametrize("form", sorted(HOSTILE_LISTS))
def test_a_hostile_special_use_listing_is_bounded(form: str) -> None:
    with pytest.raises(MailFailed) as caught:
        special_use(HOSTILE_LISTS[form])
    assert caught.value.code == "mail.protocol"


@pytest.mark.parametrize(
    "unreadable",
    [
        b"garbage",
        b'(\\Sent) "/" "a\x01b"',
        b'(\\HasNoChildren) "/" "Entw\xc3\xbcrfe"',  # 8-bit in a quoted name
        b'(\\Sent) "/" "Gesendete Objekte \xe4"',
        b'(\\Sent \\Junk "/" x',
    ],
)
def test_a_line_it_cannot_read_is_skipped_and_sent_found_among_the_rest(
    unreadable: bytes,
) -> None:
    """Review R9b-8: one unreadable line does not refuse the whole listing."""
    assert special_use([unreadable, b'(\\Sent) "/" "Sent"']).sent == "Sent"
    assert special_use([unreadable]).sent is None


@pytest.mark.parametrize(
    ("lines", "sent"),
    [
        ([(b'(\\Sent) "/" {5}', b"a\r\nbc"), b""], None),  # a line break in the name
        ([(b'(\\Sent) "/" {300}', b"a" * 300), b""], None),  # beyond 255 characters
        ([b'(\\Sent) "/" "One"', b'(\\Sent) "/" "Two"'], "One"),  # two: the first
        ([b'(\\HasChildren) "/" INBOX'], None),  # none: no copy
        ([(b'(\\Sent) "/" {2}', b"\xff\xfe"), b""], None),  # not UTF-8
    ],
)
def test_an_unusable_or_missing_sent_folder_gives_no_copy(
    lines: imap_lines.Answer, sent: str | None
) -> None:
    assert special_use(lines).sent == sent


def test_numbers_and_search_answers_are_bounded() -> None:
    assert imap_lines.number([b"1", b"17"], largest=2**32) == 17
    for bad in ([], [None], [b"x"], [b"9" * 21], [b"4294967297"]):
        with pytest.raises(MailFailed):
            imap_lines.number(bad, largest=2**32)
    assert imap_lines.search_uids([b"3 5 9", None, b""], 1, 10, most=5) == [3, 5, 9]
    for data, most in (([b"3 11"], 5), ([b"0"], 5), ([b"1 2 3"], 2), ([b"1  2"], 5)):
        with pytest.raises(MailFailed):
            imap_lines.search_uids(data, 1, 10, most=most)


def test_a_day_is_written_with_english_month_names() -> None:
    assert imap_lines.imap_date(date(2025, 12, 10)) == "10-Dec-2025"
    assert imap_lines.imap_date(date(2026, 3, 1)) == "1-Mar-2026"
