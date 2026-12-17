"""Mail in the demo (M11), through the public API only, with `--mail-stub URL` only
(never a real mail server by default):

- the administration switches mail on;
- Anna (moderator) connects the team mailbox „Team Nord Post“ of „Team Nord“ on the
  IMAP and SMTP stubs whose control routes answer at URL (the browser tests' stubs,
  `tests/support/mail_stub_process.py`, with their fixed test access, no secret of
  anyone) and switches its intake on: every new mail becomes a ticket of the space;
- a customer's mail arrives at the stub (the poll of the worker makes it a ticket a
  few minutes later), and Anna leaves an offer as a draft, not sent.

The installation must list the stub's host in `HERD_MAIL_ALLOWED_HOSTS` (its ports are
no mail ports), trust its certificate (`SSL_CERT_FILE`) and have `HERD_SECRET_KEY` (the
password is stored `enc:`). Gmail is not seeded (real Google is not checked, J1).
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

import httpx

from scripts.demo_api import call

LABEL = "Team Nord Post"
ADDRESS = "team@stub.example"
CUSTOMER = {"name": "Kerstin Kunde", "address": "kerstin@kunde.example"}
SUBJECT = "Anfrage: Wartung der Pumpe"
MAIL = (
    "From: Kerstin Kunde <kerstin@kunde.example>\r\n"
    f"To: {ADDRESS}\r\n"
    f"Subject: {SUBJECT}\r\n"
    "Message-ID: <demo-wartung-1@kunde.example>\r\n"
    "MIME-Version: 1.0\r\n"
    "Content-Type: text/plain; charset=utf-8\r\n"
    "Content-Transfer-Encoding: 8bit\r\n"
    "\r\n"
    "Guten Tag,\r\nbitte warten Sie die Pumpe in Halle 2 noch diesen Monat.\r\n"
    "Kerstin Kunde\r\n"
).encode()
DRAFT = {
    "to": [CUSTOMER],
    "subject": "Angebot Wartung",
    "text": "Guten Tag Frau Kunde,\n\nanbei unser Angebot für die Wartung.\n\nAnna Nord",
}


@dataclass(frozen=True)
class MailStub:
    """Where the stub's servers answer and its fixed test access; `deliver` puts one
    mail into its inbox."""

    imap_host: str
    imap_port: int
    smtp_host: str
    smtp_port: int
    user: str
    password: str = field(repr=False)
    deliver: Callable[[bytes], Awaitable[None]] = field(repr=False)


@dataclass
class SeededMail:
    mailbox_id: str | None = None
    draft_id: str | None = None


async def stub_at(url: str) -> MailStub:
    """The mail stub's control routes at `url` (`GET /_stub/log`, `POST /_stub/mail`)."""
    base = url.rstrip("/")
    async with httpx.AsyncClient() as client:
        answer = await client.get(f"{base}/_stub/log")
        answer.raise_for_status()
        log = answer.json()

    async def deliver(raw: bytes) -> None:
        async with httpx.AsyncClient() as client:
            (await client.post(f"{base}/_stub/mail", content=raw)).raise_for_status()

    return MailStub(
        imap_host="localhost",
        imap_port=int(log["imap_port"]),
        smtp_host="localhost",
        smtp_port=int(log["smtp_port"]),
        user=str(log["user"]),
        password=str(log["password"]),
        deliver=deliver,
    )


async def switch_on(admin: httpx.AsyncClient) -> None:
    stored = await call(admin, "GET", "/api/admin/integration-settings")
    body = {"mail_enabled": True, "version": stored["version"]}
    await call(admin, "PUT", "/api/admin/integration-settings", body)


def summary(seeded: SeededMail) -> str:
    """What the seed's last line says of mail."""
    if seeded.mailbox_id is None:
        return ""
    return f", team mailbox {LABEL} with its intake on (one mail arriving, one draft)"


async def build(
    admin: httpx.AsyncClient,
    anna: httpx.AsyncClient,
    *,
    space_id: str,
    stub: MailStub | None,
) -> SeededMail:
    """`stub`: the mail stub (none: no mail)."""
    if stub is None:
        return SeededMail()
    await switch_on(admin)
    connected = await call(
        anna,
        "POST",
        f"/api/spaces/{space_id}/mailboxes",
        {
            "kind": "imap",
            "address": ADDRESS,
            "label": LABEL,
            "username": stub.user,
            "password": stub.password,
            "imap_host": stub.imap_host,
            "imap_port": stub.imap_port,
            "imap_security": "tls",
            "smtp_host": stub.smtp_host,
            "smtp_port": stub.smtp_port,
            "smtp_security": "tls",
        },
    )
    box = connected["mailbox"]
    seeded = SeededMail(mailbox_id=str(box["id"]))
    await call(
        anna, "PATCH", f"/api/mailboxes/{box['id']}", {"intake": True, "version": box["version"]}
    )
    await stub.deliver(MAIL)
    draft = await call(anna, "POST", f"/api/mailboxes/{box['id']}/drafts", DRAFT)
    seeded.draft_id = str(draft["id"])
    return seeded
