"""Reading the inbox (plan M11 task 12): lists in bounded windows, a mail read from at
most its text budget in the reader's child, HTML as text, attachments only as scanned
downloads spooled to a file, ids judged before anything is asked, no connection held
while a provider answers, the gate and the rate limit, sealed cursors."""

import base64
import io
import uuid
from typing import IO, Any

import pytest

from app.core.config import get_settings
from app.core.spool import spool_dir
from app.modules.mail import gate, inbox, providers
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_dms import People
from tests.factories_inbox import (
    Inboxed,
    _mail_stubs,
    attachment,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    message,
    messages,
    mime,
    secret_key,
)
from tests.factories_mail import USER
from tests.factories_mailboxes import connect_imap
from tests.support.clamd_stub import EICAR, ClamdStub

__all__ = ["_mail_stubs", "inboxed", "mail_egress", "mail_stubs", "mailing", "secret_key"]

KIB = 1024


def _uid_commands(found: Inboxed, verb: bytes) -> list[bytes]:
    return [
        c[4:] for c in found.imap.state.commands() if c.upper().startswith(b"UID " + verb + b" ")
    ]


async def test_listing_a_million_mails_reads_a_bounded_window(
    people: People, inboxed: Inboxed
) -> None:
    inboxed.imap.state.box.counted = range(1, 1_000_001)
    r = await people.alice.get(messages(inboxed.id), params={"limit": 100})
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    page = r.json()
    assert len(page["items"]) == 50  # a page holds at most 50 mails, whatever is asked
    first = page["items"][0]
    assert (first["remote_id"], first["subject"]) == ("7-1000000", "Mail 1000000")
    assert first["sender"] == {"name": "Sender 1000000", "address": "s1000000@example.test"}
    assert _uid_commands(inboxed, b"SEARCH") == [b"SEARCH UID 999801:1000000"]
    r = await people.alice.get(messages(inboxed.id), params={"cursor": page["next_cursor"]})
    assert r.status_code == 200, r.text
    assert r.json()["items"][0]["subject"] == "Mail 999950"
    for command in inboxed.imap.state.commands():
        assert b"ALL" not in command.upper() and b"*" not in command


async def test_reading_fetches_at_most_the_text_budget_and_says_truncated(
    people: People, inboxed: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "mail_text_fetch_bytes", 64 * KIB)
    long = "\r\n".join(f"Zeile {n} " + "x" * 60 for n in range(4000))
    remote_id = inboxed.put(mime("Lang", long))
    r = await people.alice.get(message(inboxed.id, remote_id))
    assert r.status_code == 200, r.text
    assert r.headers["cache-control"] == "no-store"
    mail = r.json()
    assert (mail["subject"], mail["truncated"], mail["attachments_complete"]) == (
        "Lang",
        True,
        False,
    )
    assert mail["text"].startswith("Zeile 0 ") and len(mail["text"]) < 64 * KIB
    (fetch,) = _uid_commands(inboxed, b"FETCH")
    assert fetch.endswith(b"BODY.PEEK[]<0.65536>)")

    short = inboxed.put(mime("Kurz", "Hallo Anna"))
    mail = (await people.alice.get(message(inboxed.id, short))).json()
    assert (mail["text"], mail["truncated"], mail["attachments_complete"]) == (
        "Hallo Anna",
        False,
        True,
    )
    assert mail["sender"] == {"name": "Berta Beispiel", "address": "berta@example.test"}
    assert mail["to"] == [{"name": "", "address": "anna@example.test"}]


async def test_a_mail_over_the_cap_shows_its_head_only(
    people: People, inboxed: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "mail_text_fetch_bytes", 64 * KIB)
    monkeypatch.setattr(settings, "mail_max_bytes", 1024 * KIB)
    huge = "\r\n".join("y" * 70 for _ in range(16_000))
    remote_id = inboxed.put(mime("Riesig", huge))
    mail = (await people.alice.get(message(inboxed.id, remote_id))).json()
    assert (mail["subject"], mail["text"], mail["problems"]) == ("Riesig", "", ["mail.too_large"])
    assert mail["sender"]["address"] == "berta@example.test"
    assert (mail["truncated"], mail["attachments"], mail["attachments_complete"]) == (
        True,
        [],
        False,
    )
    r = await people.alice.get(attachment(inboxed.id, remote_id, 0))
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "mail.too_large"
    assert not [c for c in _uid_commands(inboxed, b"FETCH") if c.endswith(b"BODY.PEEK[])")]


async def test_an_html_only_mail_is_served_as_text_with_no_markup(
    people: People, inboxed: Inboxed
) -> None:
    html = (
        "<html><head><style>p{color:red}</style><script>alert(1)</script></head><body>"
        '<p>Hallo <b>Anna</b>, <a href="https://example.test/x">hier</a>.</p>'
        '<img src="https://tracker.example.test/pixel.gif"></body></html>'
    )
    raw = (
        "From: b@example.test\r\nSubject: HTML\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
        + html
    ).encode()
    mail = (await people.alice.get(message(inboxed.id, inboxed.put(raw)))).json()
    assert mail["from_html"] is True
    assert "Hallo Anna" in mail["text"] and "https://example.test/x" in mail["text"]
    for markup in ("<", ">", "alert", "color", "tracker"):
        assert markup not in mail["text"]


def _with_attachment(data: bytes, name: str = "bericht.pdf") -> bytes:
    encoded = base64.encodebytes(data).decode()
    return (
        "From: b@example.test\r\nSubject: Anhang\r\nMIME-Version: 1.0\r\n"
        'Content-Type: multipart/mixed; boundary="g"\r\n\r\n--g\r\n'
        "Content-Type: text/plain\r\n\r\nSiehe Anhang\r\n--g\r\n"
        f'Content-Type: text/html; name="{name}"\r\n'
        f'Content-Disposition: attachment; filename="{name}"\r\n'
        f"Content-Transfer-Encoding: base64\r\n\r\n{encoded}--g--\r\n"
    ).encode()


async def test_an_attachment_is_spooled_cut_by_the_child_scanned_and_always_a_download(
    people: People, inboxed: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = b"<html><script>alert(1)</script></html>" * 40_000  # 1.5 MB, served as bytes
    remote_id = inboxed.put(_with_attachment(payload, "bericht.html"))
    mail = (await people.alice.get(message(inboxed.id, remote_id))).json()
    assert mail["attachments"] == [
        {"index": 0, "filename": "bericht.html", "mime": "text/html", "size": len(payload)}
    ]
    files: list[tuple[IO[bytes], int]] = []
    real = providers.PROVIDERS["imap"]

    class Watching(ImapProvider):
        async def fetch_to(self, access: Any, remote_id: str, file: IO[bytes], cap: int) -> int:
            files.append((file, file.fileno()))  # an OS file: never the mail in memory
            return await real.fetch_to(access, remote_id, file, cap)

    monkeypatch.setitem(providers.PROVIDERS, "imap", Watching())
    r = await people.alice.get(attachment(inboxed.id, remote_id, 0))
    assert r.status_code == 200, r.text
    assert r.content == payload
    assert r.headers["content-type"] == "application/octet-stream"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["content-disposition"].startswith('attachment; filename="bericht.html"')
    ((written, descriptor),) = files
    assert not isinstance(written, io.BytesIO) and descriptor >= 0
    r = await people.alice.get(attachment(inboxed.id, remote_id, 1))
    assert r.status_code == 404 and r.json()["error"]["code"] == "mail.attachment_not_found"

    infected = inboxed.put(_with_attachment(EICAR, "eicar.com"))
    stub = await ClamdStub().start()
    monkeypatch.setattr(get_settings(), "clamav_address", stub.address)
    try:
        r = await people.alice.get(attachment(inboxed.id, infected, 0))
        assert r.status_code == 422 and r.json()["error"]["code"] == "attachment.rejected_by_scan"
        stub.mode = "error"
        r = await people.alice.get(attachment(inboxed.id, remote_id, 0))
        assert r.status_code == 503 and r.json()["error"]["code"] == "attachment.scan_unavailable"
    finally:
        await stub.stop()
    assert not [p for p in spool_dir().iterdir() if p.name.startswith("mail-")]


@pytest.mark.parametrize(
    ("remote_id", "index"),
    [
        ("7-1%0D%0AA1 LOGOUT", "0"),
        ("7-01", "0"),
        ("0-1", "0"),
        ("7-4294967296", "0"),
        ("abc", "0"),  # Gmail's form on an IMAP mailbox
        ("7-1", "100"),
        ("7-1", "01"),
        ("7-1", "-1"),
    ],
)
async def test_a_remote_id_or_index_of_another_form_is_404_before_any_call(
    people: People, inboxed: Inboxed, remote_id: str, index: str
) -> None:
    inboxed.put(mime("Da", "da"))
    before = inboxed.contacts()
    urls = [attachment(inboxed.id, remote_id, index)]
    if index == "0":
        urls.append(message(inboxed.id, remote_id))
    for url in urls:
        r = await people.alice.get(url)
        assert r.status_code == 404, (url, r.text)
        assert r.json()["error"]["code"] == "mail.not_found"
    assert inboxed.contacts() == before


async def test_a_mail_no_longer_there_is_404(people: People, inboxed: Inboxed) -> None:
    r = await people.alice.get(message(inboxed.id, "7-99"))
    assert r.status_code == 404 and r.json()["error"]["code"] == "mail.not_found"


async def test_a_busy_gate_answers_429_with_retry_after(people: People, inboxed: Inboxed) -> None:
    alice, box = people.users["alice"].id, uuid.UUID(inboxed.id)
    async with gate.calling(box, alice), gate.calling(box, alice):
        r = await people.alice.get(messages(inboxed.id))
    assert r.status_code == 429, r.text
    assert (r.json()["error"]["code"], r.headers["retry-after"]) == ("mail.busy", "5")
    assert (await people.alice.get(messages(inboxed.id))).status_code == 200


async def test_reading_is_rate_limited(
    people: People, inboxed: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(inbox, "LIMIT", 2)
    for _ in range(2):
        assert (await people.alice.get(messages(inboxed.id))).status_code == 200
    before = inboxed.contacts()
    r = await people.alice.get(message(inboxed.id, "7-1"))
    assert r.status_code == 429, r.text
    assert r.json()["error"]["code"] == "mail.limited" and int(r.headers["retry-after"]) > 0
    assert inboxed.contacts() == before


async def test_searching_sends_the_text_as_a_literal_and_pages_by_its_own_cursor(
    people: People, inboxed: Inboxed
) -> None:
    for n in range(3):
        inboxed.put(mime(f"Angebot {n}", "Angebot fuer Anna"))
    inboxed.put(mime("Sonst", "nichts"))
    r = await people.alice.get(
        f"{messages(inboxed.id)}/search", params={"q": 'Angebot" ALL', "limit": 2}
    )
    assert r.status_code == 200, r.text
    r = await people.alice.get(
        f"{messages(inboxed.id)}/search", params={"q": "Angebot", "limit": 2}
    )
    page = r.json()
    assert [m["subject"] for m in page["items"]] == ["Angebot 2", "Angebot 1"]
    cursor = page["next_cursor"]
    r = await people.alice.get(
        f"{messages(inboxed.id)}/search", params={"q": "Angebot", "cursor": cursor}
    )
    assert [m["subject"] for m in r.json()["items"]] == ["Angebot 0"]
    for refused in (
        {"q": "Anders", "cursor": cursor},  # another text
        {"q": "Angebot", "cursor": cursor[:-2] + "AA"},  # changed
    ):
        r = await people.alice.get(f"{messages(inboxed.id)}/search", params=refused)
        assert r.status_code == 422 and r.json()["error"]["code"] == "validation_failed"
    r = await people.alice.get(messages(inboxed.id), params={"cursor": cursor})  # another list
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_failed"
    r = await people.alice.get(f"{messages(inboxed.id)}/search", params={"q": "a\x01b"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "mail.search_invalid"


async def test_a_cursor_of_another_mailbox_is_refused(people: People, inboxed: Inboxed) -> None:
    for n in range(3):
        inboxed.put(mime(f"Mail {n}", "x"))
    other = await connect_imap(people.alice, inboxed.stubs, label="Zweites")
    page = (await people.alice.get(messages(inboxed.id), params={"limit": 1})).json()
    before = inboxed.contacts()
    r = await people.alice.get(messages(other["id"]), params={"cursor": page["next_cursor"]})
    assert r.status_code == 422, r.text
    assert r.json()["error"]["code"] == "validation_failed"
    assert inboxed.contacts() == before
    assert USER  # the same account behind both: the seal alone tells them apart
