"""Hostile mails (plan M11 Task 8, decision 13, Review Focus 2): `reading.read` and
`headers.read_head` never raise and never hang. Work is counted as Python calls
(`sys.setprofile`), never timed (plan M11, Global Constraints); where work is done in
C calls or loops without calls, a structural cap bounds it (the prepass's work on
lines and address fields, fields, characters, separators and depth; `html_text`'s
nodes and depth; `headers`' scanned bytes and field length), so the count stays faithful.

`HERD_TEST_MAIL_WALL=1` also times each shape (a loose check, off by default)."""

import os
import sys
import time
from collections.abc import Callable
from types import FrameType

import pytest

from app.modules.mail.mime import headers, prepass, problems, reading
from tests.support import mail_hostile

SHAPES = mail_hostile.SHAPES
HEAD_SHAPES = mail_hostile.HEAD_SHAPES
# The most one mail may cost: the prepass lets the parser at most `WORK_BASE` (3
# million) calls on lines and address fields at a read's size; `html_text` stops
# after 200,000 nodes (about nine calls each).
MAX_CALLS = 5_000_000
MAX_HEAD_CALLS = 100_000  # one head of a list (decision 13: 16 KiB fetched; here 1 MiB)
MAX_SECONDS = 10  # loosely: the child's CPU limit (`HERD_MAIL_PARSE_CPU_SECONDS`)


def _counted[T](function: Callable[[bytes], T], data: bytes) -> tuple[T, int]:
    count = 0

    def note(frame: FrameType, event: str, arg: object) -> None:
        nonlocal count
        if event == "call":
            count += 1

    sys.setprofile(note)
    try:
        found = function(data)
    finally:
        sys.setprofile(None)
    return found, count


@pytest.mark.parametrize("form", sorted(SHAPES))
def test_hostile_mails_stay_within_their_bounds(form: str) -> None:
    data = SHAPES[form](mail_hostile.SIZE)
    mail, calls = _counted(reading.read, data)
    assert calls < MAX_CALLS, calls
    assert set(mail.problems) <= problems.CODES
    assert len(mail.text) <= reading.TEXT_LIMIT
    assert len(mail.attachments) <= 100
    assert "javascript" not in mail.text and "<script>" not in mail.text


@pytest.mark.parametrize("form", sorted(SHAPES))
def test_the_parser_spends_no_more_than_the_prepass_counts(form: str) -> None:
    """Review RC8-3/RC8-4: the prepass's work is the parser's calls (`mime/parser.py`),
    so its cap bounds them for every shape it lets through."""
    data = SHAPES[form](mail_hostile.SIZE)
    try:
        work = prepass.measure(data).work
    except problems.TooCostly:
        return
    try:
        _, calls = _counted(reading.parse, data)
    except AssertionError:  # the parser's own assert (a line after a part)
        return
    assert calls <= work, (calls, work)


@pytest.mark.parametrize("form", sorted(HEAD_SHAPES))
def test_hostile_heads_stay_within_their_bounds(form: str) -> None:
    total = 0
    for number in range(50):  # a list page: 50 heads
        head, calls = _counted(headers.read_head, HEAD_SHAPES[form](number))
        assert calls < MAX_HEAD_CALLS, calls
        assert len(head.subject) <= headers.MAX_SUBJECT
        total += calls
    assert total < 50 * MAX_HEAD_CALLS


def test_the_prepass_refuses_before_the_parser_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    parsed: list[bytes] = []
    real = reading.parse

    def counting(raw: bytes) -> object:
        parsed.append(raw)
        return real(raw)

    monkeypatch.setattr(reading, "parse", counting)
    for form in (
        "parts_10000",
        "depth_1000",
        "nested_messages",
        "headers_million",
        "header_5mib",
        "delivery_status_blocks",
    ):
        mail = reading.read(SHAPES[form](mail_hostile.SIZE))
        assert mail.problems in ((problems.TOO_COSTLY,), (problems.HEADER_LIMIT,)), form
        assert mail.sender.address == "mallory@attacker.example", form
    assert parsed == []
    reading.read(b"Subject: fine\r\n\r\nbody\r\n")
    assert len(parsed) == 1  # the count is not vacuous


@pytest.mark.parametrize("form", ["addresses_in_to", "references_5000", "address_fields_worst"])
def test_list_fields_at_their_caps_are_read_not_refused(form: str) -> None:
    """Review deviation 8: such shapes reach the parser and `getaddresses` (their
    counted calls are judged above), cut where `read` cuts them."""
    mail = reading.read(SHAPES[form](mail_hostile.SIZE))
    assert problems.TOO_COSTLY not in mail.problems
    assert mail.sender.address == "mallory@attacker.example"


def test_a_list_field_beyond_its_cap_is_refused() -> None:
    field = b"To: " + b"a" * (prepass.MAX_LIST_FIELD_CHARS + 1) + b"\r\n\r\n"
    with pytest.raises(problems.TooCostly) as refused:
        prepass.check(field)
    assert refused.value.code == problems.HEADER_LIMIT


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (b"X: " + b"a" * (prepass.MAX_FIELD_CHARS + 1) + b"\r\n\r\n", problems.HEADER_LIMIT),
        (b"X: a\r\n" * (prepass.MAX_FIELDS + 1) + b"\r\n", problems.HEADER_LIMIT),
        (
            b"Content-Type: multipart/mixed; boundary=b\n\n"
            + b"x\n" * (prepass.WORK_BASE // 2 + 1),
            problems.TOO_COSTLY,
        ),
    ],
)
def test_the_prepass_counts_fields_characters_and_work(raw: bytes, code: str) -> None:
    with pytest.raises(problems.TooCostly) as refused:
        prepass.check(raw)
    assert refused.value.code == code


def test_the_prepass_passes_what_real_mail_holds() -> None:
    nested = (
        b"Content-Type: multipart/mixed; boundary=m\r\n\r\n--m\r\n"
        b"Content-Type: message/rfc822\r\n\r\n"
        b"Content-Type: multipart/alternative; boundary=a\r\n\r\n--a\r\n"
        b"Content-Type: text/plain\r\n\r\nx\r\n--a--\r\n--m--\r\n"
    )
    prepass.check(nested)
    prepass.check(b"Content-Type: multipart/mixed; boundary=b\r\n\r\n" + b"--b\r\n\r\nx\r\n" * 399)


@pytest.mark.skipif(not os.environ.get("HERD_TEST_MAIL_WALL"), reason="timed: on request only")
@pytest.mark.parametrize("form", sorted(SHAPES))
def test_hostile_mails_are_read_in_seconds(form: str) -> None:
    data = SHAPES[form](mail_hostile.SIZE)
    began = time.process_time()
    reading.read(data)
    assert time.process_time() - began < MAX_SECONDS
