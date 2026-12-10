"""Writing a mail (plan M11 Task 8, decision 15): `writing.compose` and its helpers.
Line breaks in a header are refused, a local part must be ASCII, an IDN domain goes
out as punycode, and what `compose` writes `read` reads back."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.modules.mail.mime import headers, problems, reading, writing
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.writing import InvalidOutgoing, Outgoing

NOW = datetime(2026, 12, 9, 14, 30, tzinfo=UTC)
ANNA = Address("Anna Müller", "anna@example.org")
DATA = Path(__file__).parent / "data" / "mail"


def _draft(**changes: object) -> Outgoing:
    values: dict[str, object] = {
        "to": (Address("Ben Beispiel", "ben@example.net"),),
        "cc": (Address("", "carla@example.com"),),
        "subject": "Grüße und ein langer Betreff " + "lang " * 30,
        "text": "Hallo Ben,\n\nwie besprochen. Ümläute und eine sehr lange Zeile "
        + "x" * 1200
        + "\n\nAnna",
        "in_reply_to": "<question-1@example.net>",
        "references": ("<start-0@example.net>", "<question-1@example.net>"),
    }
    values.update(changes)
    return Outgoing(**values)  # type: ignore[arg-type]


def test_what_compose_writes_read_reads_back() -> None:
    draft = _draft()
    raw = writing.compose(draft, sender=ANNA, message_id="<m-1@example.org>", now=NOW)
    assert all(len(line) <= 998 for line in raw.split(b"\r\n"))
    assert raw.isascii()
    mail = reading.read(raw)
    assert mail.subject == draft.subject.strip()
    assert mail.sender == ANNA
    assert mail.to == draft.to and mail.cc == draft.cc
    assert mail.text == draft.text
    assert mail.message_id == "<m-1@example.org>"
    assert mail.in_reply_to == "<question-1@example.net>"
    assert mail.references == draft.references
    assert mail.date == NOW
    assert mail.problems == () and mail.attachments == ()


def test_a_draft_without_copy_or_reference_has_no_such_header() -> None:
    raw = writing.compose(
        _draft(cc=(), in_reply_to=None, references=()),
        sender=ANNA,
        message_id="<m-2@example.org>",
        now=NOW,
    )
    head = raw.split(b"\r\n\r\n", 1)[0].lower()
    for name in (b"\r\ncc:", b"in-reply-to:", b"references:", b"bcc:"):
        assert name not in head


@pytest.mark.parametrize(
    "draft",
    [
        _draft(subject="Hallo\r\nBcc: victim@example.org"),
        _draft(subject="Hallo\nX"),
        _draft(subject="a b"),
        _draft(to=(Address("Ben\r\nBcc: x@y.z", "ben@example.net"),)),
        _draft(to=(Address("Ben", "ben@example.net\r\nBcc: x@y.z"),)),
        _draft(cc=(Address("", "carla@example.com\n"),)),
        _draft(in_reply_to="<a@b>\r\nBcc: x@y.z"),
        _draft(references=("<a@b>\nX: y",)),
    ],
)
def test_a_line_break_in_a_header_is_refused(draft: Outgoing) -> None:
    with pytest.raises(InvalidOutgoing) as refused:
        writing.compose(draft, sender=ANNA, message_id="<m-3@example.org>", now=NOW)
    assert refused.value.code == problems.HEADER_INVALID


def test_a_non_ascii_local_part_is_refused() -> None:
    with pytest.raises(InvalidOutgoing) as refused:
        writing.compose(
            _draft(to=(Address("", "jürgen@example.org"),)),
            sender=ANNA,
            message_id="<m-4@example.org>",
            now=NOW,
        )
    assert refused.value.code == problems.ADDRESS_UNSUPPORTED


@pytest.mark.parametrize(
    "address",
    [
        "no-at-sign",
        "a@",
        "@b.example",
        "a b@c.example",
        "a@b@c.example",
        "a@-bad-.example",
        '"quoted"@b.example',
    ],
)
def test_an_address_that_does_not_read_is_refused(address: str) -> None:
    with pytest.raises(InvalidOutgoing):
        writing.compose(
            _draft(to=(Address("", address),)), sender=ANNA, message_id="<m@x.example>", now=NOW
        )


def test_an_idn_domain_is_written_as_punycode() -> None:
    raw = writing.compose(
        _draft(to=(Address("Jörg", "joerg@bücher.example"),)),
        sender=ANNA,
        message_id="<m-5@example.org>",
        now=NOW,
    )
    assert b"joerg@xn--bcher-kva.example" in raw
    assert reading.read(raw).to == (Address("Jörg", "joerg@xn--bcher-kva.example"),)


def test_an_idn_domain_is_written_as_today_s_idna_names_it() -> None:
    """UTS-46 non-transitional: `ß` stays `ß` (IDNA 2003 made it `ss`, another domain)."""
    raw = writing.compose(
        _draft(to=(Address("", "post@straße.example"),)),
        sender=ANNA,
        message_id="<m-7@example.org>",
        now=NOW,
    )
    assert b"post@xn--strae-oqa.example" in raw and b"strasse" not in raw


def test_a_valid_a_label_passes_as_written() -> None:
    assert writing.domain_ascii("XN--strae-oqa.Example") == "xn--strae-oqa.example"


@pytest.mark.parametrize(
    "domain",
    [
        "bü_cher.example",
        "-bücher.example",
        "bücher..example",
        "xn--a.example",  # an ASCII label that is no A-label (review notes of RC8)
        "XN--ZZZZ.example",
    ],
)
def test_an_idn_domain_idna_refuses_is_unsupported(domain: str) -> None:
    """Unicode refused by IDNA, or an ASCII `xn--` label IDNA cannot decode."""
    with pytest.raises(InvalidOutgoing) as refused:
        writing.compose(
            _draft(to=(Address("", f"a@{domain}"),)),
            sender=ANNA,
            message_id="<m@x.example>",
            now=NOW,
        )
    assert refused.value.code == problems.ADDRESS_UNSUPPORTED


def test_no_recipient_is_refused() -> None:
    with pytest.raises(InvalidOutgoing):
        writing.compose(_draft(to=(), cc=()), sender=ANNA, message_id="<m@x.example>", now=NOW)


def test_references_keep_the_last_twenty() -> None:
    many = tuple(f"<r{n}@example.org>" for n in range(30))
    raw = writing.compose(
        _draft(references=many), sender=ANNA, message_id="<m-6@example.org>", now=NOW
    )
    assert reading.read(raw).references == many[-20:]


def test_new_message_ids_are_unique_and_of_the_domain() -> None:
    first, second = writing.new_message_id("bücher.example"), writing.new_message_id("x.example")
    assert first.startswith("<") and first.endswith("@xn--bcher-kva.example>")
    assert first != writing.new_message_id("bücher.example") and second.endswith("@x.example>")


@pytest.mark.parametrize(
    ("subject", "expected"),
    [
        ("Termin", "Re: Termin"),
        ("Re: Termin", "Re: Termin"),
        ("RE: re:Termin", "Re: Termin"),
        ("AW: Re: Termin", "Re: Termin"),
        ("", "Re: "),
        ("Rechnung", "Re: Rechnung"),
    ],
)
def test_a_reply_subject_says_re_once(subject: str, expected: str) -> None:
    assert writing.reply_subject(subject) == expected


def test_a_reply_goes_to_reply_to_when_present() -> None:
    mail = reading.read((DATA / "reply_to.eml").read_bytes())
    to, cc = writing.reply_recipients(mail, "ben@example.net", all=False)
    assert to == [Address("Ticket 77", "tickets+77@vendor.example")] and cc == []
    to, cc = writing.reply_recipients(mail, "BEN@example.net", all=True)
    assert to == [
        Address("Ticket 77", "tickets+77@vendor.example"),
        Address("", "team@example.net"),
    ]
    assert cc == [Address("Fritz, F.", "fritz@example.net")]


def test_a_reply_without_reply_to_goes_to_the_sender() -> None:
    mail = reading.read((DATA / "plain.eml").read_bytes())
    to, cc = writing.reply_recipients(mail, "ben@example.net", all=True)
    assert to == [Address("Anna Müller", "anna@example.org")] and cc == []


_LONG_ID = "<" + "i" * 240 + "@example.net>"  # 254 characters: beyond `MAX_ID`


@pytest.mark.parametrize(
    "draft",
    [
        _draft(
            to=tuple(Address("x" * 200, f"p{n}@" + "d" * 60 + ".example") for n in range(100)),
            cc=(Address("Ünïcödé " * 120, "a" * 64 + "@" + ("l" * 63 + ".") * 3 + "example"),),
            subject="s" * 998,
            in_reply_to="<" + "r" * 236 + "@example.net>",
            references=tuple(f"<{n}" + "r" * 230 + "@example.net>" for n in range(20)),
        ),
        _draft(subject="ü" * 998, in_reply_to=_LONG_ID, references=(_LONG_ID,) * 20),
        _draft(subject=("w " * 499).strip(), text="x" * 100_000),
    ],
    ids=["widest", "encoded", "spaced"],
)
def test_no_line_compose_writes_is_longer_than_smtp_allows(draft: Outgoing) -> None:
    """RFC 5322 2.1.1: at most 998 octets a line, every header field included."""
    raw = writing.compose(draft, sender=ANNA, message_id="<m-8@example.org>", now=NOW)
    assert max(len(line) for line in raw.split(b"\r\n")) <= 998


def test_an_id_beyond_max_id_is_left_out_of_a_reply() -> None:
    kept = "<k@example.net>"
    draft = _draft(in_reply_to=_LONG_ID, references=(kept, _LONG_ID))
    mail = reading.read(
        writing.compose(draft, sender=ANNA, message_id="<m-9@example.org>", now=NOW)
    )
    assert mail.in_reply_to is None and mail.references == (kept,)


def test_read_keeps_no_id_beyond_max_id() -> None:
    longest = "<" + "i" * (writing.MAX_ID - 14) + "@example.net>"
    assert len(longest) == writing.MAX_ID
    raw = (
        f"Message-ID: {_LONG_ID}\r\nIn-Reply-To: {longest}\r\nReferences: {_LONG_ID} {longest}"
        "\r\nFrom: a@example.net\r\n\r\nhi"
    ).encode()
    mail = reading.read(raw)
    assert mail.message_id is None and mail.in_reply_to == longest
    assert mail.references == (longest,)
    assert headers.read_head(raw).message_id is None


@pytest.mark.parametrize(
    "typed",
    ["=?utf-8?q?x?=", "Grüße =?iso-8859-1?q?=E4?= " + "ä" * 150, 'a "quoted" =?x?= name'],
)
def test_text_that_reads_as_an_encoded_word_goes_out_as_typed(typed: str) -> None:
    """Review RC8-7: subject, recipients' and the sender's names are written as encoded
    words of their own; what is read back is what was typed, lines stay short."""
    draft = _draft(subject=typed, to=(Address(typed, "ben@example.net"),), cc=())
    raw = writing.compose(
        draft, sender=Address(typed, "anna@example.org"), message_id="<m@x.example>", now=NOW
    )
    head = raw.split(b"\r\n\r\n", 1)[0]
    assert raw.isascii() and all(len(line) <= 78 for line in head.split(b"\r\n"))
    mail = reading.read(raw)
    assert (mail.subject, mail.to[0].name, mail.sender.name) == (typed, typed, typed)
    assert mail.to[0].address == "ben@example.net"


def test_plain_names_beside_an_encoded_one_stay_readable() -> None:
    people = (Address("=?x?=", "ben@example.net"), Address('Carla "C" Smith', "c@example.com"))
    raw = writing.compose(
        _draft(to=people, cc=()), sender=ANNA, message_id="<m@x.example>", now=NOW
    )
    mail = reading.read(raw)
    assert [(p.name, p.address) for p in mail.to] == [
        ("=?x?=", "ben@example.net"),
        ('Carla "C" Smith', "c@example.com"),
    ]
