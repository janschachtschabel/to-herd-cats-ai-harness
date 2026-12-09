"""Hostile mails (plan M11 decision 13, Review Focus 2): each shape aims at one place
where reading could do more work than its bytes, recurse, or raise. `SIZE` is what a
read fetches (`HERD_MAIL_TEXT_FETCH_BYTES`, 2 MiB); a few shapes are larger where the
plan names their size. `HEAD_SHAPES` are heads for `headers.read_head` (lists)."""

import base64
from collections.abc import Callable

SIZE = 2 * 1024 * 1024
MIB = 1024 * 1024
_HEAD = b"From: Mallory <mallory@attacker.example>\r\nSubject: hostile\r\n"


def _fill(unit: bytes, size: int) -> bytes:
    return unit * max(1, size // len(unit))


def parts_10000(size: int) -> bytes:
    body = b"".join(
        b"--b\r\nContent-Type: text/plain\r\n\r\npart %d\r\n" % n for n in range(10_000)
    )
    return _HEAD + b"Content-Type: multipart/mixed; boundary=b\r\n\r\n" + body + b"--b--\r\n"


def depth_1000(size: int) -> bytes:
    opening = b"".join(
        b"Content-Type: multipart/mixed; boundary=b%d\r\n\r\n--b%d\r\n" % (n, n)
        for n in range(1000)
    )
    return _HEAD + opening + b"Content-Type: text/plain\r\n\r\ndeep\r\n"


def nested_messages(size: int) -> bytes:
    return _HEAD + b"Content-Type: message/rfc822\r\n\r\n" * 1000 + b"\r\nbody\r\n"


def header_5mib(size: int) -> bytes:
    return _HEAD + b"X-Long: " + b"a" * (5 * MIB) + b"\r\n\r\nbody\r\n"


def folded_header_5mib(size: int) -> bytes:
    return _HEAD + b"X-Long: a\r\n" + _fill(b" folded continuation\r\n", 5 * MIB) + b"\r\nbody\r\n"


def headers_million(size: int) -> bytes:
    return _HEAD + b"X-A: b\r\n" * 1_000_000 + b"\r\nbody\r\n"


def base64_without_end(size: int) -> bytes:
    head = _HEAD + b"Content-Type: text/plain\r\nContent-Transfer-Encoding: base64\r\n\r\n"
    return head + _fill(b"QUJD*REVG!" * 7 + b"Q\r\n", size)


def base64_one_line(size: int) -> bytes:
    head = _HEAD + b"Content-Type: application/octet-stream\r\nContent-Disposition: attachment\r\n"
    return head + b"Content-Transfer-Encoding: base64\r\n\r\n" + b"QUJD" * (size // 4)


def broken_boundaries(size: int) -> bytes:
    head = _HEAD + b'Content-Type: multipart/mixed; boundary="real"\r\n\r\n--real\r\n\r\n'
    return head + _fill(b"--rea\r\n--real-x\r\n -- real\r\n--REAL\r\n", size)


def unclosed_nesting(size: int) -> bytes:
    """Fifteen levels open (under the prepass's cap), then lines the parser checks
    against every one of them."""
    opening = b"".join(
        b"Content-Type: multipart/mixed; boundary=l%d\r\n\r\n--l%d\r\n" % (n, n) for n in range(14)
    )
    return _HEAD + opening + b"Content-Type: text/plain\r\n\r\n" + _fill(b"line of text\r\n", size)


def empty_lines(size: int) -> bytes:
    return _HEAD + b"\r\n" + b"\n" * size


def delivery_status_blocks(size: int) -> bytes:
    head = _HEAD + b"Content-Type: multipart/report; boundary=r\r\n\r\n--r\r\n"
    status = b"Content-Type: message/delivery-status\r\n\r\n" + _fill(
        b"Status: 5.0.0\r\n\r\n", size
    )
    return head + status + b"--r--\r\n"


def many_attachments(size: int) -> bytes:
    unit = b"--a\r\nContent-Type: application/octet-stream\r\nContent-Disposition: attachment\r\n\r\nx\r\n"
    return _HEAD + b"Content-Type: multipart/mixed; boundary=a\r\n\r\n" + unit * 399 + b"--a--\r\n"


def html_bomb(size: int) -> bytes:
    head = _HEAD + b"Content-Type: text/html; charset=utf-8\r\n\r\n"
    unit = b'<a href="javascript:x"><b><i>&amp;&lt;x</i></b></a><img src=https://t.example/p>'
    return head + _fill(unit, size)


def html_unclosed_comment(size: int) -> bytes:
    head = _HEAD + b"Content-Type: text/html\r\n\r\n<p>text<!-- "
    return head + _fill(b"<script>never</script> -", size)


def quoted_printable_soft_breaks(size: int) -> bytes:
    head = (
        _HEAD + b"Content-Type: text/plain\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n"
    )
    return head + _fill(b"=\r\n=3D=00=FF", size)


def charset_punycode(size: int) -> bytes:
    head = _HEAD + b"Content-Type: text/plain; charset=punycode\r\n\r\n"
    return head + _fill(b"abc-defghijklmnopqrstuvwxyz0123456789", size)


def many_encoded_words(size: int) -> bytes:
    words = b" ".join([b"=?utf-8?q?=C3=A4?="] * 500)
    return b"Subject: " + words + b"\r\n" + _HEAD + b"\r\n" + _fill(b"body\r\n", size)


def nested_parens_from(size: int) -> bytes:
    return b"From: " + b"(" * 5000 + b"x@y.example\r\nSubject: s\r\n\r\nbody\r\n"


SHAPES: dict[str, Callable[[int], bytes]] = {
    function.__name__: function
    for function in (
        parts_10000,
        depth_1000,
        nested_messages,
        header_5mib,
        folded_header_5mib,
        headers_million,
        base64_without_end,
        base64_one_line,
        broken_boundaries,
        unclosed_nesting,
        empty_lines,
        delivery_status_blocks,
        many_attachments,
        html_bomb,
        html_unclosed_comment,
        quoted_printable_soft_breaks,
        charset_punycode,
        many_encoded_words,
        nested_parens_from,
    )
}


# -- heads for `read_head` (a list reads 50 heads a page) --------------------------------


def head_1mib(number: int) -> bytes:
    return b"Subject: " + b"s" * MIB + b"\r\nFrom: a@b.example\r\n\r\n"


def encoded_word_1mib(number: int) -> bytes:
    word = b"=?utf-8?b?" + base64.b64encode(b"x" * (3 * MIB // 4)) + b"?="
    return b"Subject: " + word + b"\r\nFrom: " + word + b" <a@b.example>\r\n\r\n"


def addresses_10000(number: int) -> bytes:
    people = b", ".join(b'"N\\"%d" <p%d@x.example>' % (n, n) for n in range(10_000))
    return b"From: " + people + b"\r\nSubject: many\r\n\r\n"


def folded_lines_1mib(number: int) -> bytes:
    return b"Subject: a\r\n" + _fill(b" b\r\n", MIB) + b"\r\n"


def encoded_word_starts(number: int) -> bytes:
    return b"Subject: " + _fill(b"=?x?q?", MIB) + b"\r\n\r\n"


HEAD_SHAPES: dict[str, Callable[[int], bytes]] = {
    function.__name__: function
    for function in (
        head_1mib,
        encoded_word_1mib,
        addresses_10000,
        folded_lines_1mib,
        encoded_word_starts,
    )
}


def unclosed_nesting_short_lines(size: int) -> bytes:
    """Levels open up to the prepass's cap, then the most lines it lets through."""
    from app.modules.mail.mime.prepass import MAX_DEPTH, MAX_LINES

    opening = b"".join(
        b"Content-Type: multipart/mixed; boundary=l%d\r\n\r\n--l%d\r\n" % (n, n)
        for n in range(MAX_DEPTH)
    )
    lines = MAX_LINES - 3 * MAX_DEPTH - 10
    return _HEAD + opening + b"Content-Type: text/plain\r\n\r\n" + b"x\n" * lines


SHAPES[unclosed_nesting_short_lines.__name__] = unclosed_nesting_short_lines


def boundary_checks_at_the_cap(size: int) -> bytes:
    """Four levels open and as many lines as the prepass lets the parser check."""
    from app.modules.mail.mime.prepass import MAX_CHECKS

    opening = b"".join(
        b"Content-Type: multipart/mixed; boundary=c%d\r\n\r\n--c%d\r\n" % (n, n) for n in range(4)
    )
    lines = MAX_CHECKS // 4 - 40
    return _HEAD + opening + b"Content-Type: text/plain\r\n\r\n" + b"y\n" * lines


SHAPES[boundary_checks_at_the_cap.__name__] = boundary_checks_at_the_cap
