"""Audit AU8: mail and HTML readers, and the import's files and locks."""

import errno
from pathlib import Path
from typing import Any

import pytest

from app.core import html_text
from app.core.storage import LocalStorage
from app.modules.mail.mime import headers
from app.modules.mail.mime.headers import Address
from app.modules.mail.mime.reading import read
from tests.factories_wiki import Wiki
from tests.test_wiki_import_export import PNG, _import, _tree, _zip

OPEN_HEAD = (
    "<!DOCTYPE html><html><head><meta charset=utf-8><title>Rechnung</title>"
    "<body><p>Bitte bis Freitag zahlen.</p></body></html>"
)


def _mail(sender: str, body: bytes, *kind: str) -> bytes:
    head = [f"From: {sender}", "To: team@example.org", "Subject: Frage", *kind]
    return "\r\n".join([*head, "", ""]).encode() + body


def test_au8_1_html_whose_head_end_tag_is_left_out_keeps_its_body() -> None:
    """`</head>` may be left out (HTML living standard, 13.1.2.4); browsers and mail
    programs show the body."""
    assert "Bitte bis Freitag zahlen." in html_text.to_text(OPEN_HEAD, limit=1_000).text
    assert "Bitte bis Freitag zahlen." in html_text.to_markdown(OPEN_HEAD, limit=1_000).text


def test_au8_1_a_mail_of_such_html_is_not_shown_empty() -> None:
    mail = read(
        _mail("a@example.org", OPEN_HEAD.encode(), "Content-Type: text/html; charset=utf-8")
    )
    assert "Bitte bis Freitag zahlen." in mail.text


async def test_au8_2_an_import_fails_when_the_local_store_cannot_write(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch, data_dir: Path
) -> None:
    """A full disk is the store's failure, not an unreadable entry: else the import ends
    well and every file is missing."""

    async def full(self: LocalStorage, *args: Any, **kwargs: Any) -> Any:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(LocalStorage, "put", full)
    files: dict[str, bytes | str] = {"neu.md": "# Neu\n", "_attachments/neu/a.png": PNG}
    try:
        answer = await _import(wiki.admin, wiki.space_id, _zip(files))
    except OSError:
        pass  # the test client hands an unhandled error on
    else:
        assert answer.status_code >= 500, answer.text
    assert "neu" not in await _tree(wiki.admin, wiki.space_id)


@pytest.mark.parametrize(
    "sender",
    ["kunde@example.org <kunde@example.org>", "Meier, Eva <kunde@example.org>"],
)
def test_au8_3_a_sender_whose_unquoted_name_breaks_the_rfc_keeps_her_address(
    sender: str,
) -> None:
    mail = read(_mail(sender, b"Hallo"))
    assert mail.sender.address == "kunde@example.org"


def test_au8_4_windows_1252_declared_as_latin_1_keeps_the_euro_sign() -> None:
    body = "Preis: 50 \u20ac".encode("cp1252")
    mail = read(_mail("a@example.org", body, "Content-Type: text/plain; charset=iso-8859-1"))
    assert "50 \u20ac" in mail.text or "mail.charset_unknown" in mail.problems


def test_au8_1_a_head_ends_with_the_first_element_or_text_of_the_body() -> None:
    """What may stand in a head keeps it open and unshown; anything else ends it."""
    style = "<style>p{}</style><noscript><link href=x></noscript><meta name=a><base>"
    for first in ("<p>Hallo</p>", "<div>Hallo</div>", "Hallo", "<br>Hallo"):
        found = html_text.to_text(f"<html><head>{style}\n<title>T</title>\n{first}", limit=100)
        assert found.text == "Hallo", first
    unclosed = "<head><noscript><img src=x><body>Hallo"
    assert html_text.to_text(unclosed, limit=100).text == "Hallo"


async def test_au8_2_a_damaged_entry_is_still_only_skipped(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch, data_dir: Path
) -> None:
    data = _zip({"neu.md": "# Neu\n", "_attachments/neu/a.png": PNG}, compression=0)
    at = data.index(PNG) + len(PNG) - 1
    broken = data[:at] + bytes([data[at] ^ 0xFF]) + data[at + 1 :]
    answer = await _import(wiki.admin, wiki.space_id, broken)
    assert answer.status_code == 200, answer.text
    assert answer.json()["skipped"] == [{"path": "_attachments/neu/a.png", "reason": "unreadable"}]


@pytest.mark.parametrize(
    ("field", "name", "address"),
    [
        ("chef@firma.example <x@evil.example>", "chef@firma.example", "x@evil.example"),
        ("Meier, Eva <eva@example.org>", "Meier, Eva", "eva@example.org"),
        (
            "Meier, Eva, Dr. [Praxis] <eva@example.org>",
            "Meier, Eva, Dr. [Praxis]",
            "eva@example.org",
        ),
        ("=?utf-8?q?M=C3=BCller?=, Eva <eva@example.org>", "Müller, Eva", "eva@example.org"),
    ],
)
def test_au8_3_what_stands_before_the_address_is_the_name(
    field: str, name: str, address: str
) -> None:
    raw = _mail(field, b"Hallo")
    mail = read(raw)
    assert mail.sender == Address(name, address)
    assert mail.sender.shown() == f"{name} <{address}>"
    assert headers.read_head(raw).sender == mail.sender
    assert "mail.header_invalid" not in mail.problems


@pytest.mark.parametrize(
    "field",
    [
        "a@example.org <b@example.org> <c@example.org>",  # two angle addresses
        "x@example.org <b@example.org@example.net>",  # no strict address in brackets
        "x@example.org <b @example.org>",
        "x@example.org <b..c@example.org>",
        "x@example.org <=?utf-8?q?b?=@example.org>",
        "Team: x@example.org <b@example.org>;",  # a group
        'x@example.org "y <b@example.org>',  # inside a quoted text that never ends
        "x@example.org (y <b@example.org>",  # inside a comment that never ends
        "Meier, Eva",
        "Meier, eva@example.org",
        "x@example.org <b@example.org> y",
    ],
)
def test_au8_3_what_is_ambiguous_stays_refused(field: str) -> None:
    mail = read(_mail(field, b"Hallo"))
    assert mail.sender == headers.NOBODY
    assert "mail.header_invalid" in mail.problems


def test_au8_3_a_list_goes_on_after_such_an_address() -> None:
    found = headers.listed("a@b.example <a@b.example>, Meier, Eva <e@b.example>, c@b.example")
    assert found == headers.Listed(
        (
            Address("a@b.example", "a@b.example"),
            Address("Meier, Eva", "e@b.example"),
            Address("", "c@b.example"),
        ),
        True,
        False,
    )


@pytest.mark.parametrize("charset", ["iso-8859-1", "Latin1", "us-ascii"])
def test_au8_4_a_byte_windows_1252_does_not_hold_is_a_replacement_character(charset: str) -> None:
    kind = f"Content-Type: text/plain; charset={charset}"
    mail = read(_mail("a@example.org", b"\x84Gr\xfc\xdfe\x93 \x81", kind))
    assert mail.text == "„Grüße“ \ufffd"
    subject = read(f"Subject: =?{charset}?q?50_=80?=\r\n\r\n".encode()).subject
    assert subject == "50 €"


def test_au8_4_utf_8_declared_as_us_ascii_stays_readable() -> None:
    kind = "Content-Type: text/plain; charset=us-ascii"
    assert read(_mail("a@example.org", "Grüße, 50 €".encode(), kind)).text == "Grüße, 50 €"


def test_au8_4_undeclared_text_is_still_read_as_utf_8() -> None:
    assert read(_mail("a@example.org", "50 €".encode())).text == "50 €"


@pytest.mark.parametrize(
    ("html", "markdown"),
    [
        ("<p>- eins</p>", "\\- eins"),
        ("<p>+ eins</p>", "\\+ eins"),
        ("<p>1. Mai</p>", "1\\. Mai"),
        ("<p>12) x</p>", "12\\) x"),
        ("<p>Titel<br>=====</p>", "Titel\n\\====="),
        ("<p>Titel<br>---</p>", "Titel\n\\---"),
        ("<p><span>1</span><span>. Mai</span></p>", "1\\. Mai"),
        ("<ul><li>- x</li></ul>", "- \\- x"),
        ("<blockquote><p>1. x</p></blockquote>", "> 1\\. x"),
        ("<p>a - b 1. c</p>", "a - b 1. c"),
        ("<ol><li>x</li></ol>", "1. x"),
        ("<p>-5 Grad</p>", "\\-5 Grad"),
    ],
)
def test_au8_text_never_starts_a_list_in_markdown(html: str, markdown: str) -> None:
    """R6-2 for HTML: a paragraph that begins like a list item stays a paragraph."""
    assert html_text.to_markdown(html, limit=1_000).text == markdown


@pytest.mark.parametrize(
    "own",
    [
        "---\nno_ai: true\n---\nText\x00",  # skipped: invalid text
        '---\nno_ai: true\ntitle: "a\\u0000b"\n---\nText',
        b"---\nno_ai: true\n---\n\xff",
        "---\nno_ai: true\n---\n" + "x" * 200_001,
        "---\nno_ai: true\n---\n" + "x" * 900_000,  # too large to read at all
    ],
)
async def test_au8_a_skipped_page_s_lock_stays_with_its_attachments(
    wiki: Wiki, data_dir: Path, own: str | bytes
) -> None:
    files: dict[str, bytes | str] = {
        "a.md": own,
        "a/b.md": "# B\n",
        "_attachments/a/a.png": PNG,
        "_attachments/a/b/b.png": PNG,
    }
    answer = await _import(wiki.admin, wiki.space_id, _zip(files))
    assert answer.status_code == 200, answer.text
    tree = await _tree(wiki.admin, wiki.space_id)
    locked = {}
    for path in ("a", "a/b"):
        page = (await wiki.admin.get(f"/api/pages/{tree[path]['id']}")).json()
        files_of = await wiki.admin.get(f"/api/pages/{tree[path]['id']}/attachments")
        locked[path] = (page["no_ai"], [f["no_ai"] for f in files_of.json()["items"]])
    assert locked == {"a": (True, [True]), "a/b": (False, [False])}


async def test_au8_a_second_file_of_a_page_locks_its_attachments(
    wiki: Wiki, data_dir: Path
) -> None:
    files: dict[str, bytes | str] = {
        "a.md": "# A\n",
        "a/index.md": "---\nno_ai: true\n---\n# A\n",
        "_attachments/a/a.png": PNG,
    }
    answer = await _import(wiki.admin, wiki.space_id, _zip(files))
    assert answer.json()["skipped"] == [{"path": "a/index.md", "reason": "duplicate"}]
    page_id = (await _tree(wiki.admin, wiki.space_id))["a"]["id"]
    found = await wiki.admin.get(f"/api/pages/{page_id}/attachments")
    assert [f["no_ai"] for f in found.json()["items"]] == [True]


async def test_au8_a_skipped_page_without_a_lock_locks_nothing(wiki: Wiki, data_dir: Path) -> None:
    files: dict[str, bytes | str] = {
        "a.md": "x" * 200_001,
        "a/b.md": "# B\n",
        "_attachments/a/a.png": PNG,
    }
    answer = await _import(wiki.admin, wiki.space_id, _zip(files))
    assert answer.json()["locked"] == 0, answer.text
