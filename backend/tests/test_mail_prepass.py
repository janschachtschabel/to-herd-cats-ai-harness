"""The prepass reads a mail as `email.feedparser` does (plan M11 decision 13 (1),
reviews R8-1 to R8-3): a property test over random mails made of the line forms where
the two could part (boundaries in every spelling, blank lines in each line break,
header and continuation lines, "From " lines, delivery statuses, digests, 8-bit and
RFC 2231 boundaries), compared with what the parser builds. Fixed seed, bounded
cases: deterministic and fast."""

import random
from email.message import Message

import pytest

from app.modules.mail.mime import prepass, problems, reading
from tests.test_mail_hostile import _counted

SEED = 20261209
CASES = 5_000
_ENDS = (b"\r\n", b"\n", b"\r")
_TYPES = (
    b"Content-Type: multipart/mixed; boundary=a",
    b'Content-Type: multipart/alternative; boundary="b"',
    b"Content-Type: multipart/digest; boundary=c",
    b"Content-Type: multipart/mixed; boundary=a\xff",
    b"Content-Type: multipart/mixed; boundary*=utf-8''%C3%A4",
    b"Content-Type: multipart/mixed; boundary=a:b",
    b"Content-Type: multipart/mixed",
    b"Content-Type: message/rfc822",
    b"Content-Type: message/delivery-status",
    b"Content-Type: message/partial",
    b"Content-Type: text/plain",
    b"content-type : text/html",
    b"CONTENT-TYPE: Multipart/Mixed;",
)
_BOUNDARIES = (
    b"--a",
    b"--a--",
    b"--a  ",
    b"--a--\t",
    b"--a x",
    b"--a---",
    b"--b",
    b"--b--",
    b"--c",
    b"--c--",
    b"--a\xff",
    b"--a\xff--",
    b"--a:b",
    b"--a:b--",
    b"--\xc3\xa4",
)
_LINES = (
    b"--",
    b"",
    b"",
    b"",
    b" continued",
    b"\tcontinued; boundary=b",
    b' boundary="a"',
    b"From someone",
    b"From: x@y.example",
    b":no name",
    b"X-Field: value",
    b"Reporting-MTA: dns; x",
    b"Status: 5.0.0",
    b"body text",
    b"a line: with a colon",
    b"-- a",
    b"x" * 40,
)


_MULTIPART = ((b"a", b"mixed"), (b"b", b"alternative"), (b"c", b"digest"), (b"a\xff", b"mixed"))


def _part(rng: random.Random, depth: int) -> list[bytes]:
    """A plausible part: a header block, then a body by its type."""
    roll = rng.random()
    lines = [rng.choice(_LINES) for _ in range(rng.randrange(0, 2))]
    if depth < 5 and roll < 0.45:
        boundary, sub = rng.choice(_MULTIPART)
        lines.append(b"Content-Type: multipart/" + sub + b"; boundary=" + boundary)
        lines += [b""] if rng.random() < 0.8 else []
        lines += [rng.choice(_LINES) for _ in range(rng.randrange(0, 2))]
        for _ in range(rng.randrange(0, 4)):
            lines += [b"--" + boundary] * rng.choice((1, 1, 1, 2))
            lines += _part(rng, depth + 1)
        if rng.random() < 0.8:
            lines.append(b"--" + boundary + b"--")
    elif depth < 5 and roll < 0.6:
        lines += [
            rng.choice((b"Content-Type: message/rfc822", b"Content-Type: message/delivery-status")),
            b"",
        ]
        lines += _part(rng, depth + 1)
    else:
        lines += [rng.choice(_TYPES[-3:]), b""]
    lines += [rng.choice(_LINES) for _ in range(rng.randrange(0, 3))]
    return lines


def _mail(rng: random.Random) -> bytes:
    lines = _part(rng, 0)
    for _ in range(rng.randrange(0, 4)):  # a few lines changed, dropped or added anywhere
        at = rng.randrange(len(lines) + 1)
        roll = rng.random()
        pool = rng.choice((_TYPES, _BOUNDARIES, _LINES))
        if roll < 0.4:
            lines.insert(at, rng.choice(pool))
        elif at < len(lines) and roll < 0.7:
            lines[at] = rng.choice(pool)
        elif at < len(lines):
            del lines[at]
    ended = b"".join(line + rng.choice(_ENDS) for line in lines)
    return ended[: -rng.choice((1, 2))] if rng.random() < 0.2 and ended else ended


def _built(root: Message) -> tuple[int, int, list[str], list[int]]:
    """(messages inside the root, deepest nesting, types and fields in creation order)."""
    kinds: list[str] = []
    fields: list[int] = []
    deepest = 0
    pending = [(root, 0)]
    while pending:
        part, depth = pending.pop()
        deepest = max(deepest, depth)
        kinds.append(part.get_content_type())
        fields.append(len(part))
        payload = part._payload  # type: ignore[attr-defined]  # noqa: SLF001
        if isinstance(payload, list):
            pending.extend((child, depth + 1) for child in reversed(payload))
    return len(kinds) - 1, deepest, kinds, fields


def test_the_prepass_reads_random_mails_as_the_parser_does() -> None:
    rng = random.Random(SEED)
    compared = 0
    for case in range(CASES):
        raw = _mail(rng)
        try:
            measured = prepass.measure(raw)
        except problems.TooCostly:
            continue
        try:
            root = reading.parse(raw)
        except AssertionError:  # the parser's own assert (a line after a part): unread
            continue
        parts, deepest, kinds, fields = _built(root)
        assert (measured.parts, measured.depth) == (parts, deepest), (case, raw)
        assert list(measured.kinds) == kinds, (case, raw)
        assert list(measured.fields) == fields, (case, raw)
        compared += 1
    assert compared > CASES * 9 // 10


def test_the_parser_spends_no_more_than_the_prepass_counts_on_random_mails() -> None:
    """Review RC8-3/RC8-4: the prepass's work bounds the parser's calls."""
    rng = random.Random(SEED + 1)
    compared = 0
    for case in range(CASES // 10):
        raw = _mail(rng)
        try:
            work = prepass.measure(raw).work
        except problems.TooCostly:
            continue
        try:
            _, calls = _counted(reading.parse, raw)
        except AssertionError:
            continue
        assert calls <= work, (case, raw, calls, work)
        compared += 1
    assert compared > CASES // 20


@pytest.mark.parametrize(
    "raw",
    [
        # R8-1: the first boundary right after the headers, no blank line between.
        b"Content-Type: multipart/mixed; boundary=a\r\n--a\r\nX: 1\r\n\r\nx\r\n--a--\r\n",
        # R8-2: boundary lines after a boundary belong to it, its closing form too.
        b"Content-Type: multipart/mixed; boundary=a\r\n\r\n--a\r\n--a--\r\nX: 1\r\n\r\n--a\r\n",
        # R8-3: an 8-bit boundary is matched by the lines that hold it.
        b"Content-Type: multipart/mixed; boundary=a\xff\r\n\r\n--a\xff\r\n\r\nx\r\n--a\xff\r\n",
        # A "From " line ending a header block is read again by the body.
        b"Content-Type: multipart/mixed; boundary=a\r\nX: 1\r\nFrom x\r\n\r\n--a\r\n\r\ny\r\n",
        # Delivery status blocks, and a block's own type.
        b"Content-Type: message/delivery-status\r\n\r\nA: 1\r\n\r\n"
        b"Content-Type: message/rfc822\r\nB: 2\r\n\r\nC: 3\r\n",
    ],
)
def test_the_prepass_counts_what_the_parser_builds(raw: bytes) -> None:
    measured = prepass.measure(raw)
    parts, deepest, kinds, fields = _built(reading.parse(raw))
    assert (measured.parts, measured.depth, list(measured.kinds)) == (parts, deepest, kinds)
    assert list(measured.fields) == fields


@pytest.mark.parametrize(("length", "refused"), [(70, False), (200, False), (201, True)])
def test_a_boundary_beyond_200_characters_is_too_costly(length: int, refused: bool) -> None:
    """Re-check RC2-8-2 (RFC 2046 allows 70): a longer boundary would make compiling
    the search for it cost more than its bytes; the mail is read by its head alone."""
    boundary = b"b" * length
    raw = (
        b"From: a@example.org\r\nContent-Type: multipart/mixed; boundary="
        + boundary
        + b"\r\n\r\n--"
        + boundary
        + b"\r\n\r\nx\r\n--"
        + boundary
        + b"--\r\n"
    )
    if refused:
        with pytest.raises(prepass.TooCostly):
            prepass.measure(raw)
        assert reading.read(raw).problems == (problems.TOO_COSTLY,)
    else:
        assert prepass.measure(raw).kinds == ("multipart/mixed", "text/plain")


def test_compiling_is_counted_once_per_set_of_ends_in_a_read() -> None:
    """Re-check RC2-8-2: one pattern per set of open boundaries within a read (no
    cache across reads), each counted by its length."""
    from app.modules.mail.mime.prepass_lines import Lines, pattern_chars

    lines = Lines(b"a\r\n--x\r\nb\r\n--y\r\n")
    lines.pass_over((b"--x",))
    lines.next()
    lines.pass_over((b"--x",))
    assert lines.compiled == pattern_chars((b"--x",))
    lines.pass_over((b"--y",))
    assert lines.compiled == pattern_chars((b"--x",)) + pattern_chars((b"--y",))
    assert Lines(b"").compiled == 0
