"""What a mail read only in part offers, and what one person's downloads hold (review
M11 R12-2 and R12-3): a head alone lists no attachment and none is delivered; an
attachment the view did not list is 404 before the whole mail is fetched; a mail read
whole within the text budget is cut from that one fetch; the person's share covers the
cut, and her open downloads are two at most."""

from pathlib import Path
from typing import Any

import pytest

from app.core.config import get_settings
from app.modules.mail import attachments, gate
from app.modules.mail.mime.parts import AttachmentInfo
from app.modules.mail.mime_bounded import MailBusy
from app.modules.oauth.models import OAuthClient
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
    secret_key,
    with_attachment,
)
from tests.factories_mailboxes_gmail import (
    _gmail_stub,
    _oauth_stub,
    connect_gmail,
    gmail_mailing,
    gmail_stub,
    mail_app,
    oauth_stub,
    public_url,
)
from tests.factories_oauth import oauth_units
from tests.mail_provider_contract import START
from tests.support.gmail_stub import GmailStub
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_gmail_stub",
    "_mail_stubs",
    "_oauth_stub",
    "gmail_mailing",
    "gmail_stub",
    "inboxed",
    "mail_app",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "oauth_stub",
    "oauth_units",
    "public_url",
    "secret_key",
]

KIB = 1024


def _whole_fetches(found: Inboxed) -> list[bytes]:
    return [c for c in found.imap.state.commands() if c.upper().endswith(b"BODY.PEEK[])")]


def _long_text_then(data: bytes) -> bytes:
    """A mail whose text fills the first 8 KiB, its attachment after it."""
    raw = with_attachment(data, "spaet.bin")
    return raw.replace(b"Siehe Anhang", b"Siehe Anhang " + b"t" * 8 * KIB)


async def test_an_attachment_beyond_the_part_read_is_404_and_never_fetched(
    people: People, inboxed: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "mail_text_fetch_bytes", 4 * KIB)
    remote_id = inboxed.put(_long_text_then(b"z" * 20_000))
    mail = (await people.alice.get(message(inboxed.id, remote_id))).json()
    assert (mail["truncated"], mail["attachments"], mail["attachments_complete"]) == (
        True,
        [],
        False,
    )
    r = await people.alice.get(attachment(inboxed.id, remote_id, 0))
    assert r.status_code == 404, r.text
    assert r.json()["error"]["code"] == "mail.attachment_not_found"
    assert _whole_fetches(inboxed) == []


async def test_a_mail_read_whole_is_cut_from_its_one_fetch(
    people: People, inboxed: Inboxed
) -> None:
    remote_id = inboxed.put(with_attachment(b"klein" * 100, "klein.bin"))
    r = await people.alice.get(attachment(inboxed.id, remote_id, 0))
    assert r.status_code == 200, r.text
    assert r.content == b"klein" * 100
    assert _whole_fetches(inboxed) == []


async def test_a_gmail_mail_read_by_its_head_offers_no_attachment(
    oauth_units: None,
    people: People,
    mail_app: OAuthClient,
    oauth_stub: OAuthStub,
    gmail_mailing: GmailStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    box = (await connect_gmail(people.alice, oauth_stub, mail_app)).mailbox
    monkeypatch.setattr(get_settings(), "mail_text_fetch_bytes", 4 * KIB)
    first = gmail_mailing.state.put(with_attachment(b"p" * 20_000, "foto.jpg"), arrived=START)
    mail = (await people.alice.get(message(box["id"], first))).json()
    assert (mail["subject"], mail["truncated"]) == ("Anhang", True)
    assert (mail["attachments"], mail["attachments_complete"]) == ([], False)
    r = await people.alice.get(attachment(box["id"], first, 0))
    assert r.status_code == 404, r.text
    assert r.json()["error"]["code"] == "mail.attachment_not_found"
    raw = [r for r in gmail_mailing.state.log if ("format", "raw") in r.query]
    assert raw == []  # never fetched whole for an attachment it did not list


async def test_the_persons_share_covers_the_cut_and_the_download_its_stream(
    people: People, inboxed: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    remote_id = inboxed.put(with_attachment(b"inhalt" * 50, "a.bin"))
    alice = people.users["alice"].id
    held: list[tuple[int, int]] = []
    real = attachments.attachment_bounded

    async def watching(raw_path: Path, index: int, out: Path, settings: Any) -> AttachmentInfo:
        counts = gate.gate()._held  # noqa: SLF001
        held.append((counts[("person", alice)], counts[("download", alice)]))
        return await real(raw_path, index, out, settings)

    monkeypatch.setattr(attachments, "attachment_bounded", watching)
    r = await people.alice.get(attachment(inboxed.id, remote_id, 0))
    assert r.status_code == 200, r.text
    assert held == [(1, 1)]
    assert not gate.gate()._held  # noqa: SLF001  (both given back once the stream ended)


def test_a_person_holds_at_most_two_open_downloads() -> None:
    import uuid

    found = gate.Gate()
    alice, bob = uuid.uuid4(), uuid.uuid4()
    first, second = found.download(alice), found.download(alice)
    with pytest.raises(MailBusy):
        found.download(alice)
    found.download(bob).release()
    first.release()
    first.release()  # once only
    found.download(alice).release()
    second.release()
    assert not found._held  # noqa: SLF001
