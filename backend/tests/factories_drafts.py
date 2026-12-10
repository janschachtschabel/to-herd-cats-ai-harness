"""Drafts through the API (plan M11 task 13): `drafting` (the mail stubs reachable, mail
on, Alice's IMAP mailbox connected to them), the routes, a draft made with a body and
helpers that read the SMTP stub's messages and a draft's row. Test modules import the
fixtures (`__all__`)."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail import draft_reach
from app.modules.mail.draft_models import MailDraft
from tests.factories_dms import People
from tests.factories_inbox import (
    Inboxed,
    _mail_stubs,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
)
from tests.support.clock import SettableClock

__all__ = [
    "_mail_stubs",
    "draft_clock",
    "drafting",
    "inboxed",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "secret_key",
]

NOW = datetime(2026, 3, 2, 9, 0, tzinfo=UTC)
BERTA = {"name": "Berta Beispiel", "address": "berta@example.test"}


def drafts_of(mailbox_id: object) -> str:
    return f"/api/mailboxes/{mailbox_id}/drafts"


def draft_url(draft_id: object) -> str:
    return f"/api/mail/drafts/{draft_id}"


def reply_url(mailbox_id: object, remote_id: str) -> str:
    return f"/api/mailboxes/{mailbox_id}/messages/{remote_id}/reply"


@pytest.fixture
async def drafting(people: People, inboxed: Inboxed) -> Inboxed:
    return inboxed


@pytest.fixture
def draft_clock(monkeypatch: pytest.MonkeyPatch) -> SettableClock:
    clock = SettableClock(NOW)
    monkeypatch.setattr(draft_reach, "CLOCK", clock)
    return clock


async def make_draft(
    client: AsyncClient, mailbox_id: object, *, expect: int = 201, **fields: Any
) -> dict[str, Any]:
    body: dict[str, Any] = {"to": [BERTA], "subject": "Angebot", "text": "Hallo Berta"}
    body.update(fields)
    r = await client.post(drafts_of(mailbox_id), json=body)
    assert r.status_code == expect, r.text
    found: dict[str, Any] = r.json()
    return found


async def send(
    client: AsyncClient, draft: dict[str, Any], *, again: bool = False, expect: int = 200
) -> dict[str, Any]:
    verb = "resend" if again else "send"
    r = await client.post(f"{draft_url(draft['id'])}/{verb}", json={"version": draft["version"]})
    assert r.status_code == expect, r.text
    found: dict[str, Any] = r.json()
    return found


async def draft_row(session: AsyncSession, draft_id: object) -> MailDraft | None:
    return await session.scalar(
        select(MailDraft)
        .where(MailDraft.id == uuid.UUID(str(draft_id)))
        .execution_options(populate_existing=True)
    )


def sent_messages(found: Inboxed) -> list[tuple[str, list[str], bytes]]:
    return list(found.stubs.smtp["tls"].state.messages)
