"""What mail uses of the standard library's `email`, `imaplib` and `smtplib`, and how
it behaves, in Python 3.13 (plan M11 Task 8): this fails loudly when a new Python
moves or changes one of these, before anything else can break quietly. The prepass
mirrors the parser's reading of lines and header blocks (`mime/prepass.py`), so that
reading is pinned here too."""

import email.feedparser
import email.header
import email.utils
import imaplib
import inspect
import smtplib
import sys
from datetime import UTC, datetime
from email.headerregistry import Address as HeaderAddress
from email.message import EmailMessage, Message
from email.policy import SMTP, Compat32

import pytest

from app.modules.mail.mime import parser, prepass, prepass_reader
from app.modules.mail.wire import imap_session


def test_the_python_is_3_13() -> None:
    assert sys.version_info[:2] == (3, 13)


def test_the_prepass_reads_header_lines_as_the_parser_does() -> None:
    assert email.feedparser.headerRE.pattern == r"^(From |[\041-\071\073-\176]*:|[\t ])"
    assert prepass._HEADER_LINE.pattern == rb"(From |[\041-\071\073-\176]*:|[\t ])"
    for line in (b"From x", b"Subject: y", b"\tcontinued", b" more", b":odd", b"X-A:b"):
        assert prepass._HEADER_LINE.match(line)
        assert email.feedparser.headerRE.match(line.decode())
    for line in (b"", b"body text", b"no colon here"):
        assert not prepass._HEADER_LINE.match(line)
        assert not email.feedparser.headerRE.match(line.decode())


def test_the_prepass_ends_a_boundary_line_as_the_parser_does() -> None:
    """A boundary followed by `--`, blanks and a line end only (`_parsegen`'s check)."""
    pattern = r"(?P<end>--)?(?P<ws>[ \t]*)(?P<linesep>\r\n|\r|\n)?$"
    assert email.feedparser.boundaryendRE.pattern == pattern
    assert prepass_reader.BOUNDARY_END.pattern == rb"(--)?[ \t]*(\r\n|\r|\n)?$"
    for rest in (b"", b"--", b"  \t\r\n", b"--\n", b"\r", b"x", b"-- x", b"\n\n"):
        assert bool(prepass_reader.BOUNDARY_END.match(rest)) == bool(
            email.feedparser.boundaryendRE.match(rest.decode())
        ), rest


def test_what_mime_parser_reads_of_the_parser(monkeypatch: pytest.MonkeyPatch) -> None:
    """`mime/parser.py` (review RC8-3/RC8-4) leans on the parser's insides: a
    `BufferedSubFile` with `_eofstack` and `_closed` (its matchers' stack, pushed and
    popped by its own methods); `FeedParser._input`,
    `_new_message` and `_parse_headers`; a boundary's matcher a closure over
    `separator`, a delivery status' `NLCRE.match`. Each end it meets is known."""
    lines = email.feedparser.BufferedSubFile()
    assert {"_eofstack", "_closed"} <= set(vars(lines))
    assert {"_new_message", "_parse_headers", "_parsegen"} <= set(vars(email.feedparser.FeedParser))
    source = inspect.getsource(email.feedparser.FeedParser._parsegen)
    assert "def boundarymatch(line):" in source
    assert "if not line.startswith(separator):" in source
    assert "push_eof_matcher(NLCRE.match)" in source
    seen: list[tuple[str, ...]] = []
    real = parser._starts_of

    def noting(matchers: list[object]) -> tuple[str, ...]:
        found = real(matchers)  # type: ignore[arg-type]
        seen.append(found)
        return found

    monkeypatch.setattr(parser, "_starts_of", noting)
    parser.parse(
        b"Content-Type: multipart/mixed; boundary=a\r\n\r\n--a\r\n"
        b"Content-Type: message/delivery-status\r\n\r\nA: 1\r\n\r\nB: 2\r\n--a--\r\n"
    )
    assert ("--a",) in seen and ("--a", "\r", "\n") in seen
    assert all("" not in found for found in seen)


def test_the_parser_splits_lines_at_cr_lf_and_crlf() -> None:
    parser = email.feedparser.BytesFeedParser(policy=Compat32())
    parser.feed(b"A: 1\rB: 2\nC: 3\r\n\r\nbody")
    found = parser.close()
    assert (found["A"], found["B"], found["C"]) == ("1", "2", "3")
    assert b"A: 1\rB: 2\nC: 3\r\n".splitlines() == [b"A: 1", b"B: 2", b"C: 3"]


def test_what_the_prepass_and_the_reader_ask_of_a_message() -> None:
    part = Message()
    part.set_default_type("message/rfc822")
    assert part.get_content_type() == "message/rfc822"
    part.set_raw(
        *Compat32().header_source_parse(["Content-Type: multipart/mixed;\n", ' boundary="b c"\n'])
    )
    assert part.get_content_maintype() == "multipart" and part.get_boundary() == "b c"
    assert inspect.signature(Compat32.header_fetch_parse).parameters.keys() == {
        "self",
        "name",
        "value",
    }
    rfc2231 = Message()
    rfc2231["Content-Disposition"] = "attachment; filename*=utf-8''a%C3%A4.txt"
    assert rfc2231.get_param("filename", header="content-disposition") == (
        "utf-8",
        "",
        "a\xc3\xa4.txt",
    )
    encoded = Message()
    encoded["Content-Transfer-Encoding"] = "base64"
    encoded.set_payload("YWJj")
    assert encoded.get_payload(decode=True) == b"abc"


def test_header_words_and_addresses() -> None:
    assert email.header.decode_header("=?utf-8?q?=C3=A4?=") == [(b"\xc3\xa4", "utf-8")]
    assert "strict" in inspect.signature(email.utils.getaddresses).parameters
    assert email.utils.getaddresses(["A <a@b.example>, c@d.example"], strict=True) == [
        ("A", "a@b.example"),
        ("", "c@d.example"),
    ]
    assert email.utils.getaddresses(["a <b@c> <d@e>"], strict=True) == [("", "")]
    moment = email.utils.parsedate_to_datetime("Tue, 1 Dec 2026 09:00:00 +0000")
    assert moment == datetime(2026, 12, 1, 9, tzinfo=UTC)


def test_what_writing_builds_on() -> None:
    message = EmailMessage(policy=SMTP)
    message["From"] = HeaderAddress(display_name="Ä", username="a", domain="b.example")
    message.set_content("x", subtype="plain", charset="utf-8", cte="quoted-printable")
    raw = message.as_bytes()
    assert b"\r\n" in raw and b"=?utf-8?" in raw and b"<a@b.example>" in raw
    assert email.utils.format_datetime(datetime(2026, 12, 1, tzinfo=UTC)).startswith("Tue, 01 Dec")


def test_the_wire_libraries_have_what_tasks_9a_to_9c_use() -> None:
    for name in ("authenticate", "select", "uid", "starttls", "logout", "capability"):
        assert callable(getattr(imaplib.IMAP4, name))
    assert issubclass(imaplib.IMAP4_SSL, imaplib.IMAP4)
    for name in ("ehlo", "starttls", "mail", "rcpt", "data", "rset", "has_extn", "quit"):
        assert callable(getattr(smtplib.SMTP, name))
    assert issubclass(smtplib.SMTP_SSL, smtplib.SMTP)


def test_where_the_bounded_socket_comes_in() -> None:
    """Task 9a: the mail wire hands `imaplib` and `smtplib` a socket it dialled itself
    (`wire/imap_session.BoundedIMAP4`, `wire/smtp_session.BoundedSMTP`). These are the
    points it overrides or relies on; each must still be where it was."""
    create = inspect.signature(imaplib.IMAP4._create_socket)
    assert list(create.parameters) == ["self", "timeout"]
    opening = inspect.getsource(imaplib.IMAP4.open)
    assert "self.sock = self._create_socket(timeout)" in opening
    assert "self.file = self.sock.makefile('rb')" in opening
    assert list(inspect.signature(imaplib.IMAP4.read).parameters) == ["self", "size"]
    responses = inspect.getsource(imaplib.IMAP4._get_response)
    assert "data = self.read(size)" in responses  # a literal comes through `read`
    assert "self.file.readline(" in inspect.getsource(imaplib.IMAP4.readline)
    assert "self.sock.sendall(data)" in inspect.getsource(imaplib.IMAP4.send)
    assert imaplib.Literal.pattern == rb".*{(?P<size>\d+)}$"
    starting = inspect.getsource(imaplib.IMAP4.__init__)
    assert "self.open(host, port, timeout)" in starting and "self._connect()" in starting
    assert "'PREAUTH' in self.untagged_responses" in inspect.getsource(imaplib.IMAP4._connect)
    assert "self.literal = _Authenticator(authobject).process" in inspect.getsource(
        imaplib.IMAP4.authenticate
    )
    assert list(inspect.signature(imaplib.IMAP4._simple_command).parameters) == [
        "self",
        "name",
        "args",
    ]
    # STARTTLS asks the capabilities again: `_refresh_capabilities` since 3.13.18,
    # `_get_capabilities` before (`imap_session._reread_capabilities` takes either).
    assert callable(
        getattr(imaplib.IMAP4, "_refresh_capabilities", None)
        or getattr(imaplib.IMAP4, "_get_capabilities", None)
    )
    # After the sign-in (review R9c-1): 3.13.18's `authenticate` reads them again itself,
    # exactly where it has `_refresh_capabilities`; before, `imap_session` asks.
    rereads = "self._refresh_capabilities()" in inspect.getsource(imaplib.IMAP4.authenticate)
    assert rereads == imap_session.LIBRARY_REREADS_AFTER_SIGN_IN
    assert "capabilities" in inspect.getsource(imaplib.IMAP4._get_capabilities)
    # A refused AUTHENTICATE is judged by its type and response code (review R9a-5): the
    # tagged answer comes through `_get_tagged_response`, its code is filed untagged.
    assert list(inspect.signature(imaplib.IMAP4._get_tagged_response).parameters) == [
        "self",
        "tag",
        "expect_bye",
    ]
    assert "typ, data = self._get_tagged_response(tag" in inspect.getsource(
        imaplib.IMAP4._command_complete
    )
    assert "if typ in ('OK', 'NO', 'BAD') and self._match(Response_code, dat):" in responses
    assert "auth" in inspect.getsource(smtplib.SMTP.ehlo)  # AUTH offers: esmtp_features
    sockets = inspect.signature(smtplib.SMTP._get_socket)
    assert list(sockets.parameters) == ["self", "host", "port", "timeout"]
    connecting = inspect.getsource(smtplib.SMTP.connect)
    assert "self.sock = self._get_socket(host, port, self.timeout)" in connecting
    replies = inspect.getsource(smtplib.SMTP.getreply)
    assert "self.file = self.sock.makefile('rb')" in replies
    assert "self.sock.sendall(s)" in inspect.getsource(smtplib.SMTP.send)
    assert "local_hostname" in inspect.signature(smtplib.SMTP.__init__).parameters


def test_what_sending_and_the_sent_copy_rely_on() -> None:
    """Task 9c: SMTP step by step (`wire/smtp_send`) and APPEND with two literals
    (`wire/imap_append`)."""
    putting = inspect.getsource(smtplib.SMTP.putcmd)
    assert "s = f'{cmd} {args}'" in putting and "raise ValueError(" in putting
    assert "self.send(f'{s}{CRLF}')" in putting
    docmd = inspect.getsource(smtplib.SMTP.docmd)
    assert "self.putcmd(cmd, args)" in docmd and "return self.getreply()" in docmd
    command = inspect.getsource(imaplib.IMAP4._command)
    assert "if type(literal) is type(self._command):" in command  # a bound method
    assert "literal = literator(self.continuation_response)" in command
    assert "self.send(literal)" in command and "self.send(CRLF)" in command
    assert "if not literator:" in command  # asked again for each `+`
    assert imaplib.Commands["APPEND"] == ("AUTH", "SELECTED")
    assert imaplib.Commands["LIST"] == ("AUTH", "SELECTED")
    untagged = inspect.signature(imaplib.IMAP4._untagged_response)
    assert list(untagged.parameters) == ["self", "typ", "dat", "name"]
    completing = inspect.getsource(imaplib.IMAP4._command_complete)
    assert "if typ == 'BAD':" in completing  # NO comes back as its type


def test_what_reading_the_inbox_relies_on() -> None:
    """Task 9b: how `imaplib` sends a `UID` command and keeps its answers
    (`wire/imap_fetch.answer`, `inbox`, `wire/imap_listing`)."""
    client = imaplib.IMAP4.__new__(imaplib.IMAP4)
    parts = "(UID BODY.PEEK[HEADER.FIELDS (FROM)]<0.16384>)"
    # Python 3.13.18 checks a FETCH's parts and sequence set (`_fetch_parts`,
    # `_sequence_set`); earlier 3.13 releases send both as given. Either way they go
    # as written, never quoted.
    if hasattr(imaplib.IMAP4, "_fetch_parts"):
        assert client._fetch_parts(parts) == parts
        assert client._sequence_set("1,2,3") == "1,2,3"
    uid = inspect.getsource(imaplib.IMAP4.uid)
    # 3.13.18 checks a FETCH's arguments in its own branch (`elif command == 'FETCH':`);
    # in every 3.13 a UID FETCH's answers are kept as untagged FETCH responses.
    assert "self._untagged_response(typ, dat, name)" in uid and "name = 'FETCH'" in uid
    assert "if command in ('SEARCH', 'SORT', 'THREAD'):" in uid  # SEARCH's words go as given
    command = inspect.getsource(imaplib.IMAP4._command)
    assert "data = data + bytes(' {%s}' % len(literal), self._encoding)" in command
    # 3.13.18 also refuses NUL, CR and LF in a command's words; earlier 3.13 releases do
    # not, and nothing here relies on it: every word we send has a fixed form
    # (`remote_ids`, `imap_lines`) and free text goes as a literal.
    if "_fetch_parts" in vars(imaplib.IMAP4):
        assert 'raise ValueError("NUL, CR and LF not allowed in commands")' in command
    assert imaplib._MAXLINE == 1_000_000  # a SEARCH answer's line: `imap_listing.SEARCH_BYTES`
    select = inspect.getsource(imaplib.IMAP4.select)
    assert "name = 'EXAMINE'" in select and "self.untagged_responses = {}" in select
    responses = inspect.getsource(imaplib.IMAP4._get_response)
    assert "self._append_untagged(typ, (dat, data))" in responses  # a literal as a tuple
    assert "dat = self._get_line()" in responses  # then the rest of its line
    assert "self._append_untagged(typ, self.mo.group('data'))" in responses  # [UIDNEXT n]
