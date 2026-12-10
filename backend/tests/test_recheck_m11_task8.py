"""Re-check of the fix wave of M11 Task 8 (`84b466f`, review-task-8.md „Re-check“):
proofs RC8-1 to RC8-7. Work is counted (calls, copied list elements), never timed.
Each test fails on `84b466f`."""

import asyncio
import email._parseaddr
import re
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from app.core import html_text
from app.core.config_mail import MailSettings
from app.modules.mail import mime_bounded
from app.modules.mail.mime import headers, parts, prepass, problems, reading
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.writing import InvalidOutgoing, Outgoing, compose
from tests.test_mail_hostile import MAX_CALLS, _counted

# -- RC8-1: an attached message with 8-bit text ------------------------------------------


def _forward(charset: bytes, text: bytes) -> tuple[bytes, bytes]:
    """(a mail that carries another as `message/rfc822`, that inner mail's bytes)."""
    inner = (
        b"From: Anna <anna@example.org>\r\nSubject: Hallo\r\n"
        b"Content-Type: text/plain; charset=" + charset + b"\r\n"
        b"Content-Transfer-Encoding: 8bit\r\n\r\n" + text + b"\r\n"
    )
    outer = (
        b"From: ben@example.net\r\nSubject: Fwd\r\n"
        b"Content-Type: multipart/mixed; boundary=o\r\n\r\n"
        b"--o\r\nContent-Type: text/plain\r\n\r\nsiehe Anhang\r\n"
        b"--o\r\nContent-Type: message/rfc822\r\n\r\n" + inner + b"\r\n--o--\r\n"
    )
    return outer, inner


_FORWARD, _INNER = _forward(b"utf-8", "Viele Grüße aus Köln".encode())


def test_rc8_1_an_attached_message_with_8_bit_text_has_the_size_it_is_written_with() -> None:
    """`parts._body` takes the text by `get_payload()`, which hands 8-bit bytes back as
    the characters of the part's charset: `size_of` counts characters, the child
    writes bytes, and `mime_bounded._written` refuses a file of another size."""
    ((info, part),) = parts.walk(reading.parse(_FORWARD)).attachments
    assert info.size == len(parts.content(part))


def test_rc8_1_an_attached_message_in_latin_1_is_written_as_it_was_sent() -> None:
    """In another charset than UTF-8 the bytes change too (here `ü` becomes two bytes
    under a header that still says ISO-8859-1; without a charset, U+FFFD)."""
    outer, inner = _forward(b"iso-8859-1", "Viele Grüße aus Köln".encode("latin-1"))
    ((_, part),) = parts.walk(reading.parse(outer)).attachments
    assert parts.content(part) == inner


def test_rc8_1_the_child_writes_an_attached_message_with_8_bit_text(tmp_path: Path) -> None:
    (tmp_path / "mail.eml").write_bytes(_FORWARD)
    settings = MailSettings()
    limits = SimpleNamespace(
        mail_max_bytes=settings.mail_max_bytes,
        mail_parse_cpu_seconds=settings.mail_parse_cpu_seconds,
    )
    out = tmp_path / "inner.eml"
    info = asyncio.run(mime_bounded.attachment_bounded(tmp_path / "mail.eml", 0, out, limits))
    assert out.read_bytes() == _INNER and info.size == len(_INNER)


# -- RC8-2: a group in an address field ----------------------------------------------------


class _Counting(list[Any]):
    """A list that counts the elements `plain + self` copies (`email._parseaddr` joins
    a group's addresses that way, once per address)."""

    copied = 0

    def __radd__(self, other: list[Any]) -> list[Any]:
        _Counting.copied += len(other) + len(self)
        return list.__add__(other, self)


@pytest.mark.parametrize("unit", ["@", "a,"])
def test_rc8_2_a_group_in_an_address_field_is_not_copied_again_for_every_address(
    unit: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """At the field's cap (100,000 characters) `read` took 26 s for `g:@@@…` and 5.5 s
    for `g:a,a,…` (one field; the child's CPU limit is 10 s), with about 1 million
    counted calls: the work is list copying in C. Here a fifth of the cap."""
    inner = email._parseaddr.AddrlistClass.getaddress  # noqa: SLF001

    def counting(self: Any) -> list[Any]:
        return _Counting(inner(self))

    monkeypatch.setattr(email._parseaddr.AddrlistClass, "getaddress", counting)  # noqa: SLF001
    field = ("g:" + unit * 20_000)[:20_000]
    raw = b"From: a@b.example\r\nTo: " + field.encode() + b"\r\n\r\nbody\r\n"
    prepass.check(raw)  # the prepass lets it through (and five times as much)
    _Counting.copied = 0
    headers.listed(field, limit=headers.MAX_LIST_FIELD)
    assert _Counting.copied <= 10 * len(field), _Counting.copied


# -- RC8-3: short lines within the size cap ---------------------------------------------------


@pytest.mark.parametrize(
    ("line", "nesting"),
    [
        (b"12.50,3\n", (b"mixed",)),  # a mail with a text and a file: one level
        (b"2026-12-09,3\n", (b"signed", b"mixed")),  # the same, signed: two levels
    ],
)
def test_rc8_3_a_file_of_short_lines_within_the_default_size_is_not_refused(
    line: bytes, nesting: tuple[bytes, ...]
) -> None:
    """Ruling R8-6: lines alone are linear work; a 25 MiB mail of an ordinary shape
    reads. The prepass still caps lines: 2 + nesting of work a line against 0.3 a
    byte, so lines under 10 bytes (one level) or 13.4 bytes (two) are refused."""
    head = b"From: anna@example.org\nSubject: Zahlen\n"
    closing = b""
    for level, kind in enumerate(nesting):
        head += b"Content-Type: multipart/%s; boundary=b%d\n\n--b%d\n" % (kind, level, level)
        closing = b"\n--b%d--\n" % level + closing
    head += b"Content-Type: text/plain\n\nHallo\n--b%d\n" % (len(nesting) - 1)
    head += b"Content-Type: text/csv\nContent-Disposition: attachment; filename=z.csv\n\n"
    size = MailSettings().mail_max_bytes - 1_000
    raw = head + line * ((size - len(head) - len(closing)) // len(line)) + closing
    try:
        prepass.check(raw)
    except problems.TooCostly as refused:
        pytest.fail(f"refused as {refused.code}")


# -- RC8-4: the largest mail and the child's memory -------------------------------------------


def test_rc8_4_the_largest_mail_the_prepass_admits_fits_the_child_s_memory(
    tmp_path: Path,
) -> None:
    """`config_mail.py` says a mail at the setting's maximum fits the child's 1 GiB;
    one of short lines that are not ASCII (two bytes a character in the parser's text)
    does not: the child ends for want of memory, `mail.too_costly` by the kill."""
    largest = next(
        bound.le
        for bound in MailSettings.model_fields["mail_max_bytes"].metadata
        if hasattr(bound, "le")
    )
    head = b"From: anna@example.org\nContent-Type: text/csv; charset=utf-8\n"
    head += b"Content-Disposition: attachment; filename=z.csv\n\n"
    line = "ä,b,c\n".encode()  # 7 bytes: the shortest the prepass admits at this size
    raw = head + line * ((largest - 1_000 - len(head)) // len(line))
    prepass.check(raw)
    (tmp_path / "mail.eml").write_bytes(raw)
    limits = SimpleNamespace(mail_max_bytes=largest, mail_parse_cpu_seconds=10)
    out = tmp_path / "z.csv"
    info = asyncio.run(mime_bounded.attachment_bounded(tmp_path / "mail.eml", 0, out, limits))
    assert info.size == out.stat().st_size


# -- RC8-5: lines inside many quotes ------------------------------------------------------------


def test_rc8_5_lines_inside_nested_quotes_stay_within_the_call_bound() -> None:
    """Every line asks every open container for its prefix by a call: 199 quotes and
    99,000 lines (500 KiB, under `MAX_NODES`) cost 61 million calls as text (22
    million before the fix wave; as Markdown the output limit ends it early)."""
    markup = "<blockquote>" * 199 + "<br>a" * 99_000
    _, calls = _counted(
        lambda data: html_text.to_text(data.decode(), limit=500_000), markup.encode()
    )
    assert calls < MAX_CALLS, calls


# -- RC8-6: an address in the text swallows the escape after it ---------------------------------

# GFM's autolink literal runs from `https://`, `http://` or `www.` up to white space or
# `<`: a backslash before that `<` becomes part of the address and the `<` opens raw HTML.
_AUTOLINK_THEN_HTML = re.compile(r"(?:https?://|www\.)[^\s<]*\\<", re.IGNORECASE)


@pytest.mark.parametrize(
    "markup",
    [
        "https://x.example/&lt;img src=x onerror=alert(1) x=&gt;",
        "<a href='https://ok.example/a'></a>&lt;img src=x onerror=alert(1) x=&gt;",
    ],
)
def test_rc8_6_an_address_in_the_text_does_not_take_the_escape_of_what_follows(
    markup: str,
) -> None:
    """`mdast-util-from-markdown` with `micromark-extension-gfm` (the frontend's) reads
    `https://x.example/\\<img src=x onerror=alert(1) x=\\>` as a link to
    `https://x.example/\\` and an `html` node `<img src=x onerror=alert(1) x=\\>`
    (checked by hand with the frontend's packages)."""
    shown = html_text.to_markdown(markup, limit=10_000).text
    assert not _AUTOLINK_THEN_HTML.search(shown), shown


# -- RC8-7: an encoded word typed into a draft -----------------------------------------------------

_NOW = datetime(2026, 12, 10, tzinfo=UTC)
_BEN = Address("", "ben@example.net")


def _composed(subject: str, name: str = "") -> bytes | None:
    draft = Outgoing((Address(name, "anna@example.org"),), (), subject, "t", None, ())
    try:
        return compose(draft, sender=_BEN, message_id="<m@example.net>", now=_NOW)
    except InvalidOutgoing:
        return None  # refusing such a draft is a fix too


def test_rc8_7_no_control_character_goes_out_through_an_encoded_word() -> None:
    """`_header_text` refuses control characters as typed, but `email` decodes an
    RFC 2047 word in the value and writes what it held: NUL and ESC, raw."""
    raw = _composed("=?utf-8?b?ABtbMzFt?=")  # NUL ESC [31m
    if raw is not None:
        head = raw.split(b"\r\n\r\n", 1)[0]
        assert b"\x00" not in head and b"\x1b" not in head, head


@pytest.mark.parametrize("typed", ["=?utf-8?q?x?=", "=?utf-8?b?QW5nZWJvdA==?= heute"])
def test_rc8_7_what_a_person_typed_is_what_goes_out(typed: str) -> None:
    """The subject and the name a person (or an agent's released draft) wrote are sent
    as written, not as the text an encoded word in them stands for."""
    raw = _composed(typed, typed)
    if raw is not None:
        back = reading.read(raw)
        assert back.subject == typed
        assert back.to[0].name == typed
