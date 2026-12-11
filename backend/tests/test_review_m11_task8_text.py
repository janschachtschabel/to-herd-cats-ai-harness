"""Review of M11 Task 8 (mail as pure functions): proofs of the findings R8-7 to R8-11,
what leaves `read`, `read_head`, `html_text` and `compose` and should not. Each test
fails on the task's head 1ebcb75.
"""

from datetime import UTC, datetime

import pytest

from app.core import html_text
from app.modules.mail.mime import headers, reading, text, transport, writing
from app.modules.mail.mime.headers import Address

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
ME = Address("Me", "me@example.org")


def _strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, tuple | list):
        return [found for item in value for found in _strings(item)]
    if hasattr(value, "__dataclass_fields__"):
        return [f for name in value.__dataclass_fields__ for f in _strings(getattr(value, name))]
    return []


# -- R8-7: lone surrogates leave `read` and `read_head` ------------------------------------

SURROGATE_HEADS = {
    "utf-7 subject": b"Subject: =?utf-7?q?a+2AA-b?=\r\nFrom: a@example.org\r\n\r\n",
    "unicode-escape subject": b"Subject: =?unicode-escape?q?a\\ud800b?=\r\nFrom: a@example.org\r\n\r\n",
    "utf-7 name": b"From: =?utf-7?q?a+2AA-b?= <a@example.org>\r\n\r\n",
}
SURROGATE_MAILS = {
    **SURROGATE_HEADS,
    "utf-7 body": b"From: a@example.org\r\nContent-Type: text/plain; charset=utf-7\r\n\r\nhi +2AA- x",
    "8-bit content type": b"From: a@example.org\r\nContent-Type: application/\xff\xfe\r\n\r\nhi",
    "unicode-escape file name": (
        b"From: a@example.org\r\n"
        b"Content-Type: application/pdf; name*=unicode-escape''a%5Cud800\r\n\r\nhi"
    ),
}


@pytest.mark.parametrize("form", sorted(SURROGATE_HEADS))
def test_r8_7_no_lone_surrogate_leaves_read_head(form: str) -> None:
    """A list page reads 50 heads in the process: one such subject, and the page's
    JSON (or the row's INSERT) fails with `UnicodeEncodeError`."""
    head = headers.read_head(SURROGATE_HEADS[form])
    for value in _strings(tuple(head)):
        value.encode("utf-8")


@pytest.mark.parametrize("form", sorted(SURROGATE_MAILS))
def test_r8_7_no_lone_surrogate_leaves_read(form: str) -> None:
    """In the child `transport.dumps` raises, the child exits 1 and the whole mail is
    `mail.too_costly`."""
    mail = reading.read(SURROGATE_MAILS[form])
    for value in _strings(tuple(mail)):
        value.encode("utf-8")
    transport.dumps(mail)


def test_r8_7_the_escape_codecs_are_refused_as_the_module_says() -> None:
    """`_REFUSED_CODECS` spells them with underscores; `codecs.lookup(...).name` gives
    `unicode-escape` and `raw-unicode-escape`."""
    assert text.codec("unicode_escape") is None
    assert text.codec("raw_unicode_escape") is None


# -- R8-8: preformatted text leaves its list item or quote, and its fence ------------------


def test_r8_8_preformatted_text_in_a_list_item_stays_inside_its_fence() -> None:
    """The lines after the first are written without the item's indentation, so
    CommonMark ends the item (and the fenced block in it) at the first of them: the
    rest is Markdown again, raw HTML, links and images included (checked with the
    frontend's `mdast-util-from-markdown`: an `html` node, a `javascript:` link and
    an image)."""
    html = (
        "<ul><li><pre>x\n&lt;img src=x onerror=alert(1)&gt;\n"
        "[c](javascript:alert(1)) ![p](https://tracker.example/p.png)</pre></li></ul>"
    )
    lines = html_text.to_markdown(html, limit=10_000).text.split("\n")
    assert lines[0].startswith("- ")
    assert all(line.startswith("  ") for line in lines[1:] if line), lines


def test_r8_8_preformatted_text_in_a_quote_stays_inside_its_fence() -> None:
    html = "<blockquote><pre>a\n\n&lt;script&gt;alert(1)&lt;/script&gt;</pre></blockquote>"
    lines = html_text.to_markdown(html, limit=10_000).text.split("\n")
    assert all(line.startswith(">") for line in lines), lines


# -- R8-9: IDNA 2003 maps a domain onto another one ------------------------------------------


def test_r8_9_a_domain_is_never_written_as_another_domain() -> None:
    """Python's `idna` codec is IDNA 2003: `straße.example` becomes `strasse.example`,
    which under today's IDNA (2008, `xn--strae-oqa.example`) is someone else's domain."""
    draft = writing.Outgoing(
        to=(Address("", "post@straße.example"),),
        cc=(),
        subject="s",
        text="t",
        in_reply_to=None,
        references=(),
    )
    try:
        raw = writing.compose(draft, sender=ME, message_id="<x@example.org>", now=NOW)
    except writing.InvalidOutgoing:
        return
    assert b"strasse.example" not in raw


# -- R8-10: a reply's `In-Reply-To` goes out beyond SMTP's line length ------------------------


def test_r8_10_no_line_of_a_reply_is_longer_than_smtp_allows() -> None:
    """`read` hands back a `Message-ID` of up to 997 characters; `compose` takes it as
    `In-Reply-To` and writes a line of 1,009 octets (RFC 5322 2.1.1: at most 998)."""
    theirs = b"Message-ID: <" + b"a" * 985 + b"@example.net>\r\nFrom: a@example.net\r\n\r\nhi"
    # Adjusted for ruling R8-10 (read keeps at most 250 characters per id): `read`
    # now gives back no such id, so the draft names it as a caller could.
    replied = reading.read(theirs).message_id or "<" + "a" * 985 + "@example.net>"
    draft = writing.Outgoing(
        to=(Address("", "a@example.net"),),
        cc=(),
        subject="Re: s",
        text="t",
        in_reply_to=replied,
        references=(replied,),
    )
    try:
        raw = writing.compose(draft, sender=ME, message_id="<x@example.org>", now=NOW)
    except writing.InvalidOutgoing:
        return
    assert max(len(line) for line in raw.split(b"\r\n")) <= 998


# -- R8-11: a link's address keeps control characters ------------------------------------------


def test_r8_11_no_control_character_leaves_html_text_in_a_links_address() -> None:
    """`html_writer` says it never writes a control character; `link_target` drops
    only C0 and DEL, and `Writer.syntax` writes the address as it is."""
    html = '<a href="https://example.org/\u0085a b\u009f">t</a>'
    for shown in (html_text.to_markdown(html, limit=1_000), html_text.to_text(html, limit=1_000)):
        assert not any(mark in shown.text for mark in "\u0085 \u009f"), shown.text
