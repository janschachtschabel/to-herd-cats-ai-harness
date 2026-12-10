"""Reading an inbox through the API (plan M11 task 12): `inboxed` (the mail stubs
reachable, mail on, Alice's IMAP mailbox connected to them), helpers that put a mail
into the IMAP stub's inbox and name the routes, and `quick_imap` (the IMAP provider
with deadlines of tenths of a second). Test modules import the fixtures (`__all__`)."""

import base64
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.mail import inbox, providers, remote_ids
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories_dms import People
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import (
    _mail_stubs,
    connect_imap,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
)
from tests.support.clock import SettableClock
from tests.support.imap_stub import ImapStub
from tests.support.imap_stub_box import Mail

__all__ = [
    "_mail_stubs",
    "inbox_clock",
    "inboxed",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "quick_imap",
    "secret_key",
]

ARRIVED = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)


@dataclass
class Inboxed:
    stubs: MailStubs
    box: dict[str, Any]  # Alice's mailbox as connecting answered it

    @property
    def imap(self) -> ImapStub:
        return self.stubs.imap["tls"]

    @property
    def id(self) -> str:
        return str(self.box["id"])

    def put(self, raw: bytes, *, uid: int | None = None) -> str:
        found = self.imap.state.box.put(Mail(raw, ARRIVED), uid)
        return remote_ids.imap_id(self.imap.state.box.validity, found)

    def contacts(self) -> int:
        return self.imap.state.connections


def messages(mailbox_id: object) -> str:
    return f"/api/mailboxes/{mailbox_id}/messages"


def message(mailbox_id: object, remote_id: str) -> str:
    return f"{messages(mailbox_id)}/{remote_id}"


def attachment(mailbox_id: object, remote_id: str, index: object) -> str:
    return f"{message(mailbox_id, remote_id)}/attachments/{index}"


@pytest.fixture
async def inboxed(people: People, mailing: MailStubs) -> Inboxed:
    box = await connect_imap(people.alice, mailing)
    return Inboxed(mailing, box)


@pytest.fixture
def quick_imap(monkeypatch: pytest.MonkeyPatch) -> ImapProvider:
    provider = ImapProvider(call_seconds=0.6, command_seconds=0.3)
    monkeypatch.setitem(providers.PROVIDERS, "imap", provider)
    return provider


@pytest.fixture
def inbox_clock(monkeypatch: pytest.MonkeyPatch) -> SettableClock:
    clock = SettableClock(datetime(2026, 3, 2, 9, 0, tzinfo=UTC))
    monkeypatch.setattr(inbox, "CLOCK", clock)
    return clock


def mime(subject: str, body: str, *, sender: str = "Berta Beispiel <berta@example.test>") -> bytes:
    return (
        f"From: {sender}\r\nTo: anna@example.test\r\nSubject: {subject}\r\n"
        "Message-ID: <m1@example.test>\r\nDate: Sun, 1 Mar 2026 09:00:00 +0000\r\n"
        f"Content-Type: text/plain; charset=utf-8\r\n\r\n{body}\r\n"
    ).encode()


def with_attachment(data: bytes, name: str = "bericht.pdf") -> bytes:
    """A mail of a text and one attachment `name` holding `data` (base64)."""
    encoded = base64.encodebytes(data).decode()
    return (
        "From: b@example.test\r\nSubject: Anhang\r\nMIME-Version: 1.0\r\n"
        'Content-Type: multipart/mixed; boundary="g"\r\n\r\n--g\r\n'
        "Content-Type: text/plain\r\n\r\nSiehe Anhang\r\n--g\r\n"
        f'Content-Type: text/html; name="{name}"\r\n'
        f'Content-Disposition: attachment; filename="{name}"\r\n'
        f"Content-Transfer-Encoding: base64\r\n\r\n{encoded}--g--\r\n"
    ).encode()
