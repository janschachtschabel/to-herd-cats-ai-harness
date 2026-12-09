"""Review of M11 Task 8 (mail as pure functions): proofs of the findings R8-1 to R8-6,
the bounds a hostile mail or HTML escapes. Work is counted (Python calls, or the
characters a C call copies), never timed. Each test fails on the task's head 1ebcb75.
"""

import sys
from collections.abc import Callable
from email.message import Message
from types import FrameType

import pytest

from app.core import html_text, html_writer
from app.modules.mail.mime import prepass, problems, reading

MAX_CALLS = 5_000_000  # `tests/test_mail_hostile.py`'s bound for one mail
_HEAD = b"From: Mallory <mallory@attacker.example>\r\nSubject: hostile\r\n"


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


def _shape(root: Message) -> tuple[int, int, int]:
    """(parts, deepest nesting, longest header field) of what the parser built."""
    parts = deepest = longest = 0
    pending = [(root, 0)]
    while pending:
        part, depth = pending.pop()
        parts += 1
        deepest = max(deepest, depth)
        longest = max([longest, *(len(value) for _, value in part.raw_items())])
        payload = part._payload  # type: ignore[attr-defined]  # noqa: SLF001
        if isinstance(payload, list):
            pending.extend((child, depth + 1) for child in payload if isinstance(child, Message))
    return parts, deepest, longest


def _passes(raw: bytes) -> bool:
    try:
        prepass.check(raw)
    except problems.TooCostly:
        return False
    return True


def _within_the_prepass_caps(raw: bytes) -> None:
    """What the prepass lets through, the parser builds within the prepass's caps."""
    if not _passes(raw):
        return
    parts, deepest, longest = _shape(reading.parse(raw))
    assert deepest <= prepass.MAX_DEPTH, deepest
    assert parts <= prepass.MAX_SEPARATORS + 1, parts
    assert longest <= prepass.MAX_FIELD_CHARS, longest


# -- R8-1: a boundary line that ends a header block is not seen ---------------------------


def _no_blank_line_nesting(levels: int, lines: int) -> bytes:
    """Each multipart's first boundary follows its headers at once (no blank line):
    the parser pushes the line back and reads it as the boundary; the prepass ends
    the block with it and never looks at it again."""
    opening = b"".join(
        b"Content-Type: multipart/mixed; boundary=l%d\r\n--l%d\r\n" % (n, n) for n in range(levels)
    )
    return _HEAD + opening + b"Content-Type: text/plain\r\n\r\n" + b"x\r\n" * lines


def test_r8_1_nesting_behind_a_boundary_without_a_blank_line_is_counted() -> None:
    _within_the_prepass_caps(_no_blank_line_nesting(100, 10))


def test_r8_1_such_nesting_stays_within_the_call_bound() -> None:
    mail, calls = _counted(reading.read, _no_blank_line_nesting(100, 100_000))  # 305 KiB
    assert calls < MAX_CALLS, calls


# -- R8-2: the parser skips boundary lines that follow a boundary, the end line too ------


def _closed_at_once(inside: bytes) -> bytes:
    """`--b` and then `--b--`: the parser takes the second as one more boundary line
    of the same break (it does not close); the prepass takes it as the end and reads
    everything after it as an epilogue."""
    return _HEAD + b"Content-Type: multipart/mixed; boundary=b\r\n\r\n--b\r\n--b--\r\n" + inside


def test_r8_2_parts_behind_a_doubled_boundary_are_counted() -> None:
    parts = b"".join(b"X: y\r\n\r\npart %d\r\n--b\r\n" % n for n in range(10_000))
    _within_the_prepass_caps(_closed_at_once(parts))


def test_r8_2_nesting_behind_a_doubled_boundary_stays_within_the_call_bound() -> None:
    opening = b"".join(
        b"Content-Type: multipart/mixed; boundary=l%d\r\n\r\n--l%d\r\n" % (n, n) for n in range(100)
    )
    raw = _closed_at_once(opening + b"Content-Type: text/plain\r\n\r\n" + b"x\r\n" * 100_000)
    mail, calls = _counted(reading.read, raw)
    assert calls < MAX_CALLS, calls


def test_r8_2_a_field_behind_a_doubled_boundary_is_measured() -> None:
    long_field = b"Content-Type: text/plain; " + b'x="' * 100_000 + b"\r\n\r\nbody\r\n"
    _within_the_prepass_caps(_closed_at_once(long_field))


# -- R8-3: a boundary of 8-bit bytes is read by two policies --------------------------------


def test_r8_3_parts_of_an_8_bit_boundary_are_counted() -> None:
    """The prepass asks a `Message` of the default `compat32` (8-bit bytes become
    replacement characters: no line can match), the parser runs under `reading.RAW`
    (the bytes stay: every line matches)."""
    parts = b"".join(
        b"--b\xff\r\nContent-Type: text/plain\r\n\r\npart %d\r\n" % n for n in range(10_000)
    )
    raw = _HEAD + b"Content-Type: multipart/mixed; boundary=b\xff\r\n\r\n" + parts
    _within_the_prepass_caps(raw)


# -- R8-4: a `message/rfc822` attachment is written again to measure it --------------------


def test_r8_4_measuring_a_message_attachment_stays_within_the_call_bound() -> None:
    """`parts.content` serialises the inner message (`as_bytes`): `email` folds every
    header anew, and a long header of short words costs dozens of calls a word."""
    inner = b"".join(b"X-%d: " % n + b"a " * 4_500 + b"\r\n" for n in range(110))
    raw = _HEAD + b"Content-Type: message/rfc822\r\n\r\n" + inner + b"\r\nbody\r\n"  # 1 MiB
    assert _passes(raw)
    mail, calls = _counted(reading.read, raw)
    assert calls < MAX_CALLS, calls


# -- R8-5: a table row's cells are found by joining the whole row, each time ----------------


def test_r8_5_a_wide_table_row_is_not_joined_again_for_every_cell(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    copied = 0
    real = html_writer.Writer.since

    def counting(self: html_writer.Writer, mark: int) -> str:
        nonlocal copied
        found = real(self, mark)
        copied += len(found)
        return found

    monkeypatch.setattr(html_writer.Writer, "since", counting)
    html = "<table><tr>" + "<td>a" * 20_000  # 100 KiB, 40,000 of the 200,000 nodes
    shown = html_text.to_text(html, limit=500_000)
    assert not shown.truncated
    # 99,000 cells (2 MiB of HTML, under `MAX_NODES`) copy 20 billion characters: 79 s.
    assert copied <= 100 * len(html), copied


# -- R8-6: an ordinary large mail is refused by the line cap --------------------------------


def test_r8_6_a_mail_within_the_size_cap_with_a_long_text_attachment_is_read() -> None:
    """`MAX_LINES` (500,000) fits the 2 MiB a read fetches; `attachment_bounded` runs
    the same prepass over the whole mail (up to `HERD_MAIL_MAX_BYTES`, 25 MiB)."""
    table = b"0123456789,abcdef\r\n" * 600_000  # an 11 MiB CSV file, sent as it is
    raw = (
        b"From: a@example.org\r\nContent-Type: multipart/mixed; boundary=b\r\n\r\n--b\r\n"
        b"Content-Type: text/plain\r\n\r\nSee the attachment.\r\n--b\r\n"
        b"Content-Type: text/csv\r\nContent-Disposition: attachment; filename=rows.csv\r\n\r\n"
        + table
        + b"--b--\r\n"
    )
    assert len(raw) < 25 * 1024 * 1024
    prepass.check(raw)
