"""Second re-check of M11 Task 8 (`9026481`, review-task-8.md „Second re-check“):
proofs RC2-8-1 to RC2-8-4. Work is counted (calls, characters searched), never timed;
one test runs the real child at its defaults. Each test fails on `9026481`."""

import asyncio
import base64
import re
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.core.config_mail import MailSettings
from app.modules.mail import mime_bounded
from app.modules.mail.mime import parser, prepass, reading
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.writing import InvalidOutgoing, Outgoing, compose
from tests.test_mail_hostile import MAX_CALLS, _counted

MIB = 1024 * 1024

# -- RC2-8-1: every line read one by one searches the whole text fed so far ---------------


def _lines_after_a_long_line(long: bytes, lines: int) -> bytes:
    """A multipart whose preamble is one long line, then short lines in the same
    piece fed: each is read by `readline`, with the long line still in the text."""
    head = b"From: mallory@attacker.example\nContent-Type: multipart/mixed; boundary=x\n\n"
    return head + long + b"\n" + b"a\n" * lines


def test_rc2_8_1_a_line_read_alone_does_not_search_all_the_text_kept(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`_Text._complete` runs two `rfind` over the whole text kept for every line read
    one by one; the text keeps what was read until the next piece is fed. The prepass
    counts 4 calls a line and sees none of it."""
    raw = _lines_after_a_long_line(b"x" * MIB, 20_000)
    assert prepass.measure(raw).work < prepass.WORK_BASE // 10
    searched = 0
    real = parser._Text._complete  # noqa: SLF001

    def counting(text: parser._Text) -> int:  # noqa: SLF001
        nonlocal searched
        searched += len(text._text)  # noqa: SLF001  # what the two `rfind` may walk
        return real(text)

    monkeypatch.setattr(parser._Text, "_complete", counting)  # noqa: SLF001
    parser.parse(raw)
    assert searched <= 20 * len(raw), searched // len(raw)


def test_rc2_8_1_the_child_reads_short_lines_after_a_long_one() -> None:
    """2.3 MiB the prepass admits at a sixth of its work: the real child, at its
    defaults, runs into its CPU limit (22 s of searching were measured without it)."""
    raw = _lines_after_a_long_line(b"\xe4" * (2 * MIB), 120_000)
    assert prepass.measure(raw).work < prepass.WORK_BASE // 5
    settings = MailSettings()
    limits = SimpleNamespace(
        mail_max_bytes=settings.mail_max_bytes,
        mail_parse_cpu_seconds=settings.mail_parse_cpu_seconds,
    )
    mail = asyncio.run(mime_bounded.read_bounded(raw, limits, complete=True))
    assert mail.sender is not None and mail.sender.address == "mallory@attacker.example"


# -- RC2-8-2: a pattern is compiled, in Python, for every new set of open boundaries -------


def _long_boundaries(depth: int, siblings: int, length: int) -> bytes:
    """`depth` multiparts inside one another, then `siblings` multiparts side by side,
    every boundary its own and `length` characters long, each with a body to hand on."""
    out = []
    for level in range(depth):
        boundary = b"b" * length + b"%02d" % level
        out.append(
            b'Content-Type: multipart/mixed; boundary="' + boundary + b'"\n\n--' + boundary + b"\n"
        )
    out.append(b"Content-Type: multipart/mixed; boundary=R\n\n")
    for number in range(siblings):
        boundary = b"%06d" % number + b"c" * length
        out.append(
            b'--R\nContent-Type: multipart/mixed; boundary="' + boundary + b'"\n\n--' + boundary
        )
        out.append(b"\nContent-Type: text/plain\n\nbody\nmore\n")
    return b"From: mallory@attacker.example\n" + b"".join(out)


def _fresh() -> None:
    """Forget every compiled pattern, as the child does that reads one mail (the
    parser's and the prepass's own are kept per read since the fix)."""
    re.purge()


@pytest.mark.parametrize(("depth", "siblings"), [(10, 20), (9, 60), (9, 190), (0, 195)])
def test_rc2_8_2_long_boundaries_cost_no_more_than_the_prepass_counts(
    depth: int, siblings: int
) -> None:
    """`parser._next_start` and `prepass_lines._next_start` compile a pattern of all
    open separators for each new set of them; `re`'s compiler is Python, about 5 calls
    a character, and no cap counts it (a boundary may be 10,000 characters, 12 deep,
    400 messages). Rulings RC2-8-2: a boundary beyond 200 characters is refused, and
    the longest admitted cost no more than the prepass counts."""
    with pytest.raises(prepass.TooCostly):
        prepass.measure(_long_boundaries(depth, siblings, 9_900))
    raw = _long_boundaries(depth, siblings, 194)  # at most 200 characters with its number
    assert len(raw) < MIB
    try:
        work = prepass.measure(raw).work
    except prepass.TooCostly:
        return  # refused as too costly: within its bound
    _fresh()
    _, calls = _counted(reading.parse, raw)
    assert calls <= work, (calls, work)


def test_rc2_8_2_a_mail_of_long_boundaries_stays_within_the_call_bound() -> None:
    raw = _long_boundaries(10, 20, 9_900)
    _fresh()
    _, calls = _counted(reading.read, raw)
    assert calls < MAX_CALLS, calls


# -- RC2-8-3: an encoded word in an address is interpreted ---------------------------------

_NOW = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
_ME = Address("Jan", "jan@example.org")


def _word(data: bytes) -> str:
    return "=?utf-8?b?" + base64.b64encode(data).decode("ascii") + "?="


def _composed(*, to: Address, subject: str = "Angebot", sender: Address = _ME) -> bytes:
    draft = Outgoing(
        to=(to,), cc=(), subject=subject, text="Hallo", in_reply_to=None, references=()
    )
    return compose(draft, sender=sender, message_id="<1@example.org>", now=_NOW)


@pytest.mark.parametrize("name", ["", "Ben"])
def test_rc2_8_3_an_address_goes_out_as_it_was_written(name: str) -> None:
    """RC8-7's ruling: compose never interprets an RFC 2047 word in typed text. The
    local part of an address may be one (`=`, `?` and `_` are atom characters), and
    `email` decodes it: the header names another mailbox than the draft showed."""
    typed = _word(b"vorstand") + "@example.net"
    try:
        wire = _composed(to=Address(name, typed))
    except InvalidOutgoing:
        return  # refusing it is a fix too
    assert b"vorstand@example.net" not in wire
    assert [person.address for person in reading.read(wire).to] == [typed]


def test_rc2_8_3_the_sender_s_address_goes_out_as_it_is() -> None:
    typed = _word(b"vorstand") + "@example.org"
    try:
        wire = _composed(to=Address("", "ben@example.net"), sender=Address("", typed))
    except InvalidOutgoing:
        return
    sender = reading.read(wire).sender
    assert sender is not None and sender.address == typed


# -- RC2-8-4: a lone surrogate is no `InvalidOutgoing` -------------------------------------


@pytest.mark.parametrize("subject", ["=?x \udc80", "a\ud800b"])
def test_rc2_8_4_a_lone_surrogate_in_a_subject_is_refused_with_a_code(subject: str) -> None:
    with pytest.raises(InvalidOutgoing):
        _composed(to=Address("", "ben@example.net"), subject=subject)


def test_rc2_8_4_a_lone_surrogate_in_a_name_is_refused_with_a_code() -> None:
    """Without `=?` it goes out as `=?unknown-8bit?q?…?=`, with it `compose` raises
    `UnicodeEncodeError`."""
    for name in ("Ben \udc80", "=?Ben \udc80"):
        with pytest.raises(InvalidOutgoing):
            _composed(to=Address(name, "ben@example.net"))
