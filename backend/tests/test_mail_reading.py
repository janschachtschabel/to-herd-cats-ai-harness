"""Reading a mail (plan M11 Task 8, decision 12): `reading.read` over its bytes, the
bounded head reader `headers.read_head`, `text.clean`."""

from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.modules.mail.mime import headers, parts, problems, reading, text
from app.modules.mail.mime.headers import Address

DATA = Path(__file__).parent / "data" / "mail"
SAMPLES = sorted(DATA.glob("*.eml"))
BERLIN_WINTER = timezone(timedelta(hours=1))

EXPECTED: dict[str, dict[str, object]] = {
    "plain": {
        "subject": "Grüße aus Hamburg",
        "sender": Address("Anna Müller", "anna@example.org"),
        "to": (Address("Ben Beispiel", "ben@example.net"),),
        "text": "Hallo Ben,\n\nviele Grüße aus Hamburg!\nEin sehr langer Satz, der weich "
        "umbrochen wird, weil quoted-printable nicht mehr als 76 Zeichen je Zeile mag.\n\n"
        "Anna",
        "date": datetime(2026, 12, 1, 9, 0, tzinfo=BERLIN_WINTER),
        "message_id": "<plain-1@example.org>",
        "attachments": (),
        "from_html": False,
        "problems": (),
    },
    "html_only": {
        "subject": "Angebot der Woche",
        "sender": Address("Newsletter", "news@shop.example"),
        "text": "Großes Angebot: 50 % Rabatt.\n\n"
        "Zum Angebot (https://shop.example/angebot) oder hier klicken.",
        "from_html": True,
        "attachments": (),
        "problems": (),
    },
    "alternative": {
        "text": "Passt dir Freitag um 10 Uhr?",
        "from_html": False,
        "attachments": (),
    },
    "attachments": {
        "text": "Anbei die Unterlagen.",
        "attachments": (
            ("Vertrag Müller.pdf", "application/pdf", 309),
            ("logo.png", "image/png", 58),
            ("notiz.txt", "text/plain", 22),
        ),
        "problems": (),
    },
    "forwarded": {
        "subject": "Fwd: Termin",
        "text": "Siehe unten.",
        "attachments": (("", "message/rfc822", None),),
    },
    "reply_to": {
        "sender": Address("Support", "noreply@vendor.example"),
        "reply_to": (Address("Ticket 77", "tickets+77@vendor.example"),),
        "to": (Address("", "ben@example.net"), Address("", "team@example.net")),
        "cc": (Address("Fritz, F.", "fritz@example.net"),),
        "in_reply_to": "<question-1@example.net>",
        "references": ("<start-0@example.net>", "<question-1@example.net>"),
        "date": datetime(2026, 12, 6, 23, 45, tzinfo=UTC),
    },
    "broken_charset": {
        "subject": "Rohes Ü im Betreff",
        "text": "Text mit �� kaputten Bytes.",
        "date": None,
        "problems": (problems.CHARSET_UNKNOWN,),
    },
}


def test_every_sample_has_its_expectations() -> None:
    assert {path.stem for path in SAMPLES} == set(EXPECTED)


@pytest.mark.parametrize("path", SAMPLES, ids=lambda p: p.stem)
def test_reading_real_world_mails(path: Path) -> None:
    mail = reading.read(path.read_bytes())
    for field, expected in EXPECTED[path.stem].items():
        found = getattr(mail, field)
        if field == "attachments":
            assert [(a.filename, a.mime) for a in found] == [e[:2] for e in expected]  # type: ignore[attr-defined]
            sizes = [e[2] for e in expected]  # type: ignore[attr-defined]
            assert all(s is None or a.size == s for a, s in zip(found, sizes, strict=True))
            assert [a.index for a in found] == list(range(len(found)))
        elif field == "date" and expected is not None:
            assert found == expected
        else:
            assert found == expected, field
    assert set(mail.problems) <= problems.CODES
    assert mail.attachments_complete and not mail.truncated


def test_the_text_part_wins_over_the_html_part() -> None:
    mail = reading.read((DATA / "alternative.eml").read_bytes())
    assert "HTML version" not in mail.text and not mail.from_html


def test_html_leaves_the_child_only_as_text() -> None:
    """Script, form, meta refresh, image and a `javascript:` link: none of them in what
    `read` gives (the child gives exactly what `read` gives, `test_mail_bounded`)."""
    mail = reading.read((DATA / "html_only.eml").read_bytes())
    shown = repr(mail)
    for gone in (
        "evil.example",
        "track.example",
        "hunter2",
        "Passwort senden",
        "steal",
        "Secret title",
        "color",
        "javascript",
        "<",
        ">",
    ):
        assert gone not in mail.text, gone
    assert "track.example" not in shown and "evil.example" not in shown


def test_no_control_character_leaves_read() -> None:
    raw = (
        b"From: =?utf-8?q?A=00n=C2=85na=E2=80=AEevil?= <anna@example.org>\r\n"
        b"Subject: =?utf-8?b?"
        + __import__("base64").b64encode("Bet\x00reff zwei‮gnp.exe⁦x\x1b[31m".encode())
        + b"?=\r\n"
        b"Content-Type: text/plain; charset=utf-8\r\n\r\n"
        b"Zeile\x00eins\x07\r\nzwei\xe2\x80\xa8drei \xc2\x9b\x1b[0m\r\n"
    )
    for mail in (reading.read(raw),):
        for value in (mail.subject, mail.sender.name, mail.text):
            assert not any(ord(c) < 32 and c not in "\n\t" for c in value), repr(value)
            assert not any(0x7F <= ord(c) < 0xA0 for c in value), repr(value)
            assert " " not in value and " " not in value
        for value in (mail.subject, mail.sender.name):
            assert not any(c in value for c in "‪‫‬‭‮⁦⁧⁨⁩‎‏\n")
        assert mail.text == "Zeileeins\nzwei\ndrei [0m"
        assert mail.subject == "Betreff zweignp.exex[31m"
    head = headers.read_head(raw)
    assert head.subject == mail.subject and head.sender == mail.sender


def test_clean_keeps_line_feed_and_tab_in_a_body_only() -> None:
    assert text.clean("a\tb\r\nc\rd e", header=False) == "a\tb\nc\nd\ne"
    assert text.clean(" a\tb\r\nc d‏ ", header=True) == "a b  c d"


def test_a_display_name_never_replaces_the_address() -> None:
    raw = (
        b'From: "boss@bank.example" <evil@attacker.example>\r\n'
        b'Reply-To: "=?utf-8?q?Boss_<boss@bank.example>?=" <evil@attacker.example>\r\n'
        b"Cc: =?utf-8?q?Boss_<boss@bank.example>?= <evil@attacker.example>\r\n"
        b"Subject: x\r\n\r\nbody\r\n"
    )
    mail = reading.read(raw)
    assert mail.sender == Address("boss@bank.example", "evil@attacker.example")
    assert mail.sender.shown() == "boss@bank.example <evil@attacker.example>"
    assert mail.reply_to == (Address("Boss <boss@bank.example>", "evil@attacker.example"),)
    assert mail.cc == () and problems.HEADER_INVALID in mail.problems  # never boss@…
    assert headers.read_head(raw).sender.address == "evil@attacker.example"


def test_a_sender_without_an_address_is_named_as_a_problem() -> None:
    mail = reading.read(b"From: just a name\r\nSubject: x\r\n\r\nbody\r\n")
    assert mail.sender == Address("", "")
    assert problems.HEADER_INVALID in mail.problems


def test_a_cut_mail_reads_what_is_there_and_says_incomplete() -> None:
    raw = (DATA / "attachments.eml").read_bytes()
    cut = raw[: raw.index(b"Content-Type: image/png")]
    mail = reading.read(cut, complete=False)
    assert mail.text == "Anbei die Unterlagen."
    assert [a.filename for a in mail.attachments] == ["Vertrag Müller.pdf"]
    assert mail.truncated and not mail.attachments_complete


def test_a_long_text_is_cut_at_the_limit() -> None:
    raw = b"Subject: x\r\nContent-Type: text/plain\r\n\r\n" + b"word " * 1000
    mail = reading.read(raw, text_limit=100)
    assert len(mail.text) == 100 and mail.truncated


def test_a_refused_mail_still_shows_its_head() -> None:
    raw = b"From: Anna <anna@example.org>\r\nSubject: Viele Teile\r\n"
    raw += b"Content-Type: multipart/mixed; boundary=b\r\n\r\n" + b"--b\r\n\r\nx\r\n" * 500
    mail = reading.read(raw)
    assert mail.problems == (problems.TOO_COSTLY,)
    assert mail.subject == "Viele Teile" and mail.sender.address == "anna@example.org"
    assert mail.text == "" and not mail.attachments_complete


def test_read_head_reads_the_five_fields_of_a_list() -> None:
    head = headers.read_head((DATA / "attachments.eml").read_bytes())
    assert head.subject == "Unterlagen"
    assert head.sender == Address("Dora", "dora@example.org")
    assert head.date == datetime(2026, 12, 4, 11, 0, tzinfo=UTC)
    assert head.message_id == "<att-1@example.org>"
    assert head.content_type == "multipart/mixed" and head.has_attachments
    plain = headers.read_head((DATA / "plain.eml").read_bytes())
    assert plain.content_type == "text/plain" and not plain.has_attachments
    assert headers.read_head(b"").sender == Address("", "")
    cut = headers.read_head(b"Subject: only a piece of a he")  # a head cut at 16 KiB
    assert cut.subject == "only a piece of a he"


def test_an_attached_message_is_measured_and_written_as_it_was_sent() -> None:
    """Review R8-4: from the parts the parser kept, never folded again."""
    inner = (
        b"From: a@b.example\r\nSubject: =?x?q?y?=\r\n folded \xff\r\n"
        b"Content-Type: multipart/mixed; boundary=i\r\n\r\npre\r\n--i\r\n"
        b"Content-Type: text/plain\r\n\r\none\r\n--i\r\n\r\ntwo\r\n--i--\r\nepi"
    )
    raw = (
        b"From: m@x.example\r\nContent-Type: multipart/mixed; boundary=o\r\n\r\n--o\r\n"
        b"Content-Type: message/rfc822\r\n\r\n" + inner + b"\r\n--o--\r\n"
    )
    ((info, part),) = parts.walk(reading.parse(raw)).attachments
    assert parts.content(part) == inner
    assert info.size == len(inner) == reading.read(raw).attachments[0].size


@pytest.mark.parametrize(
    "charset", ["utf-7", "UTF7", "unicode-escape", "unicode_escape", "punycode"]
)
def test_a_refused_charset_reads_with_replacement_characters_and_says_so(charset: str) -> None:
    """Review R8-7: codec names compared alike however they are spelled; `utf-7`
    refused too (its decoder yields lone surrogates)."""
    assert text.codec(charset) is None
    raw = b"From: a@example.org\r\nContent-Type: text/plain; charset=" + charset.encode()
    mail = reading.read(raw + b"\r\n\r\nhi +2AA- \\ud800 x")
    assert mail.text.startswith("hi") and problems.CHARSET_UNKNOWN in mail.problems
    mail.text.encode("utf-8")


def test_clean_puts_a_replacement_character_for_a_lone_surrogate() -> None:
    assert text.clean("a\ud800b\udfff", header=True) == "a�b�"
    assert text.clean("a\ud800\nb", header=False) == "a�\nb"


def _with(fields: bytes) -> bytes:
    return b"From: a@example.net\r\nSubject: s\r\n" + fields + b"\r\n\r\nhi\r\n"


def test_an_address_field_beyond_ten_thousand_characters_reads_whole() -> None:
    """Review deviation 8: To, Cc, Reply-To and From read up to 100,000 characters."""
    people = [f"person{n}@long-domain-of-a-company.example" for n in range(400)]
    raw = _with(b"To: " + ", ".join(people).encode())
    assert len(raw) > 16_000
    mail = reading.read(raw)
    assert [person.address for person in mail.to] == people
    assert mail.problems == ()


def test_more_than_five_hundred_addresses_are_cut_and_named() -> None:
    people = b",".join(b"p%d@x.example" % n for n in range(10_000))[:100_000]
    mail = reading.read(_with(b"Cc: " + people.rsplit(b",", 1)[0]))
    assert len(mail.cc) == headers.MAX_ADDRESSES == 500
    assert mail.cc[-1] == Address("", "p499@x.example")
    assert mail.problems == (problems.HEADER_LIMIT,)


def test_references_keep_the_last_twenty_and_more_are_named() -> None:
    ids = [f"<{n}@x.example>" for n in range(5_000)]
    mail = reading.read(_with(b"References: " + " ".join(ids).encode()))
    assert mail.references == tuple(ids[-20:])
    assert mail.problems == (problems.HEADER_LIMIT,)
    assert reading.read(_with(b"References: " + " ".join(ids[:20]).encode())).problems == ()


def test_a_date_beyond_what_utc_holds_or_outside_the_years_is_unknown() -> None:
    """Review M11 R14-1: a stranger's `Date` whose UTC instant overflows, or lies
    outside 1970–2399, reads as no date, so no reader's UTC conversion meets it."""
    from datetime import UTC, datetime, timedelta, timezone

    from app.modules.mail.mime.headers import date_of

    assert date_of("Fri, 31 Dec 9999 23:59:59 -1200") is None
    assert date_of("Sat, 1 Jan 2400 00:00:00 +0000") is None
    assert date_of("Wed, 31 Dec 1969 23:59:59 +0000") is None
    kept = date_of("Sun, 1 Mar 2026 09:00:00 +0100")
    assert kept == datetime(2026, 3, 1, 8, tzinfo=UTC)
    assert kept is not None and kept.utcoffset() == timezone(timedelta(hours=1)).utcoffset(None)
