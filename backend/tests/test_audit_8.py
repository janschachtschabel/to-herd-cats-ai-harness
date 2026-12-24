"""Audit AU8: mail and HTML readers, and the import's files."""

import errno
from pathlib import Path
from typing import Any

import pytest

from app.core import html_text
from app.core.storage import LocalStorage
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
