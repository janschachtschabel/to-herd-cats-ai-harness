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


def html_parts(size: int) -> bytes:
    """Many HTML parts that belong together (audit AU7-3): all of them are read, within
    the bounds of one."""
    head = _HEAD + b"Content-Type: multipart/mixed; boundary=h\r\n\r\n"
    part = b"--h\r\nContent-Type: text/html\r\n\r\n" + _fill(b"<b>x</b>", size // 190) + b"\r\n"
    return head + part * 190 + b"--h--\r\n"


def text_alternatives(size: int) -> bytes:
    """Alternatives in alternatives, each with a long blank plain part."""
    opening = b"".join(
        b"Content-Type: multipart/alternative; boundary=v%d\r\n\r\n--v%d\r\n\r\n%s\r\n--v%d\r\n"
        % (n, n, b" " * (size // 9), n)
        for n in range(9)
    )
    return _HEAD + opening + b"Content-Type: text/html\r\n\r\n<p>deep</p>\r\n"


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
        html_parts,
        text_alternatives,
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
    """Levels open up to the prepass's cap, then the most short lines its work lets
    through that the parser holds against every open boundary (each starts as the
    outermost one does, and none ends a part)."""
    from app.modules.mail.mime.prepass import MAX_DEPTH, MESSAGE_CALLS, WORK_BASE

    opening = b"".join(
        b"Content-Type: multipart/mixed; boundary=l%d\r\n\r\n--l%d\r\n" % (n, n)
        for n in range(MAX_DEPTH)
    )
    room = WORK_BASE - (MAX_DEPTH + 1) * (MESSAGE_CALLS + 100)
    lines = room // (10 + MAX_DEPTH)
    return _HEAD + opening + b"Content-Type: text/plain\r\n\r\n" + b"--l0x\n" * lines


def short_lines_at_the_cap(size: int) -> bytes:
    """One level open and as many short lines held against its boundary as the
    prepass's work allows."""
    from app.modules.mail.mime.prepass import MESSAGE_CALLS, WORK_BASE

    head = _HEAD + b"Content-Type: multipart/mixed; boundary=c\r\n\r\n--c\r\n\r\n"
    return head + b"--cy\n" * ((WORK_BASE - 2 * (MESSAGE_CALLS + 100)) // 11)


def boundary_never_comes(size: int) -> bytes:
    """Review note (re-check of Task 8): a multipart whose boundary never comes, its
    body 2-byte lines the parser reads one by one as a preamble."""
    return _HEAD + b"Content-Type: multipart/mixed; boundary=n\r\n\r\n" + _fill(b"x\n", size)


def boundary_never_comes_at_the_cap(size: int) -> bytes:
    """The same with as many lines as the prepass's work lets through."""
    from app.modules.mail.mime.prepass import MESSAGE_CALLS, READ_CALLS, WORK_BASE

    head = _HEAD + b"Content-Type: multipart/mixed; boundary=n\r\n\r\n"
    return head + b"x\n" * ((WORK_BASE - MESSAGE_CALLS - 1_000) // (READ_CALLS + 1))


def boundary_without_blank_line(size: int) -> bytes:
    """Review R8-1: each first boundary right after its part's headers."""
    opening = b"".join(
        b"Content-Type: multipart/mixed; boundary=l%d\r\n--l%d\r\n" % (n, n) for n in range(100)
    )
    return _HEAD + opening + b"Content-Type: text/plain\r\n\r\n" + _fill(b"x\r\n", size)


def doubled_boundary(size: int) -> bytes:
    """Review R8-2: `--b` then `--b--`, which the parser takes as one boundary."""
    parts = b"".join(b"X: y\r\n\r\npart %d\r\n--b\r\n" % n for n in range(10_000))
    head = _HEAD + b"Content-Type: multipart/mixed; boundary=b\r\n\r\n--b\r\n--b--\r\n"
    return head + parts


def eight_bit_boundary(size: int) -> bytes:
    """Review R8-3: a boundary of 8-bit bytes, matched by the parser's policy."""
    parts = b"".join(
        b"--b\xff\r\nContent-Type: text/plain\r\n\r\npart %d\r\n" % n for n in range(10_000)
    )
    return _HEAD + b"Content-Type: multipart/mixed; boundary=b\xff\r\n\r\n" + parts


def message_attachment_of_short_words(size: int) -> bytes:
    """Review R8-4: an attached message whose headers are long runs of short words."""
    inner = b"".join(b"X-%d: " % n + b"a " * 4_500 + b"\r\n" for n in range(220))
    return _HEAD + b"Content-Type: message/rfc822\r\n\r\n" + inner + b"\r\nbody\r\n"


def wide_table_row(size: int) -> bytes:
    """Review R8-5: one table row of 99,000 cells (just under `html_text.MAX_NODES`)."""
    head = _HEAD + b"Content-Type: text/html\r\n\r\n<table><tr>"
    return head + b"<td>a" * 99_000


def html_tags_on_short_lines(size: int) -> bytes:
    """Nodes for `html_text` and lines for the parser from the same bytes."""
    head = _HEAD + b"Content-Type: multipart/mixed; boundary=h\r\n\r\n--h\r\n"
    return head + b"Content-Type: text/html\r\n\r\n" + _fill(b"<b>\n", size)


def addresses_in_to(size: int) -> bytes:
    """Deviation 8: a 100,000-character To of 10,000 addresses (500 are read)."""
    people = b",".join(b"p%d@x.example" % n for n in range(10_000))[:100_000]
    return _HEAD + b"To: " + people.rsplit(b",", 1)[0] + b"\r\n\r\nbody\r\n"


def references_5000(size: int) -> bytes:
    """Deviation 8: References with 5,000 ids (the last 20 are kept)."""
    ids = b" ".join(b"<%d@x.example>" % n for n in range(5_000))
    return _HEAD + b"References: " + ids + b"\r\nIn-Reply-To: <4999@x.example>\r\n\r\nbody\r\n"


def address_fields_worst(size: int) -> bytes:
    """The address fields at what `getaddresses` spends most on per character, as many
    as the prepass's work lets through."""
    from app.modules.mail.mime.prepass import ADDRESS_WORK, MAX_LIST_FIELD_CHARS, WORK_BASE

    field = b"@" * (MAX_LIST_FIELD_CHARS - 10)  # 10 calls a character, the most found
    fit = WORK_BASE // (ADDRESS_WORK * MAX_LIST_FIELD_CHARS) - 1  # room for the lines
    names = (b"To", b"Cc", b"Reply-To")[:fit]
    return _HEAD + b"".join(name + b": " + field + b"\r\n" for name in names) + b"\r\nbody\r\n"


def _address_field() -> int:
    """Three address fields that the prepass's work lets through whole."""
    from app.modules.mail.mime.prepass import ADDRESS_WORK, WORK_BASE

    return (WORK_BASE // ADDRESS_WORK - 50_000) // 3


_ADDRESS_FIELD = _address_field()


def groups_in_address_fields(size: int) -> bytes:
    """Review RC8-2: three groups as long as the prepass lets through, one of `@`, one
    of a comma after every character, one of short addresses (`email._parseaddr`
    copied a group's list once per address)."""
    cap = _ADDRESS_FIELD
    fields = (
        b"To: " + (b"g:" + b"@" * cap)[:cap],
        b"Cc: " + (b"g:" + b"a," * cap)[:cap],
        b"Reply-To: " + (b"g:" + b"a@b.c," * cap)[:cap],
    )
    return _HEAD + b"\r\n".join(fields) + b"\r\n\r\nbody\r\n"


def address_marks(size: int) -> bytes:
    """Quotes, comments and angle brackets the address pass reads."""
    cap = _ADDRESS_FIELD
    fields = (
        b"To: " + (b"<>" * cap)[:cap],
        b"Cc: " + (b'"\\",' * cap)[:cap],
        b"Reply-To: " + (b"(),;:" * cap)[:cap],
    )
    return _HEAD + b"\r\n".join(fields) + b"\r\n\r\nbody\r\n"


def short_lines_after_a_long_one(size: int) -> bytes:
    """Re-check RC2-8-1: a preamble of one long 8-bit line, then short lines read one
    by one with the long line still in the text kept."""
    head = _HEAD + b"Content-Type: multipart/mixed; boundary=x\r\n\r\n"
    return head + b"\xe4" * size + b"\n" + b"a\n" * 120_000


def long_boundaries(size: int) -> bytes:
    """Re-check RC2-8-2: nine levels and 60 parts side by side, each boundary of the
    longest length admitted (200 characters) and its own: a pattern compiled per set."""
    out = [_HEAD]
    for level in range(9):
        boundary = b"b" * 198 + b"%02d" % level
        out.append(
            b'Content-Type: multipart/mixed; boundary="%s"\r\n\r\n--%s\r\n' % (boundary, boundary)
        )
    out.append(b"Content-Type: multipart/mixed; boundary=R\r\n\r\n")
    for number in range(60):
        boundary = b"%06d" % number + b"c" * 194
        out.append(
            b'--R\r\nContent-Type: multipart/mixed; boundary="%s"\r\n\r\n--%s\r\n'
            % (boundary, boundary)
        )
        out.append(b"Content-Type: text/plain\r\n\r\nbody\r\nmore\r\n")
    return b"".join(out)


for _shape in (
    short_lines_after_a_long_one,
    long_boundaries,
    groups_in_address_fields,
    address_marks,
    unclosed_nesting_short_lines,
    short_lines_at_the_cap,
    boundary_never_comes,
    boundary_never_comes_at_the_cap,
    boundary_without_blank_line,
    doubled_boundary,
    eight_bit_boundary,
    message_attachment_of_short_words,
    wide_table_row,
    html_tags_on_short_lines,
    addresses_in_to,
    references_5000,
    address_fields_worst,
):
    SHAPES[_shape.__name__] = _shape
