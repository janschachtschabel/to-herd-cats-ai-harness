"""Review of M11 Task 13 (drafts and sending): each test proves one finding of
`.superpowers/sdd/m11/review-task-13.md` and is red on the reviewed head for the reason
its docstring names."""

import asyncio
import uuid
from collections.abc import Sequence
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.config import get_settings
from app.modules.audit.models import AuditLog
from app.modules.integrations.models import IntegrationSetting
from app.modules.mail import providers
from app.modules.mail.draft_models import MailDraft
from app.modules.mail.provider import Access
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories import login
from tests.factories_dms import People
from tests.factories_drafts import (
    BERTA,
    draft_url,
    drafting,
    drafts_of,
    inboxed,
    mailing,
    make_draft,
    send,
)
from tests.factories_inbox import Inboxed
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import (
    MAILBOXES,
    _mail_stubs,
    imap_body,
    mail_egress,
    mail_stubs,
    secret_key,
)
from tests.real_db import MakeRealClient, RealDb

__all__ = [
    "_mail_stubs",
    "drafting",
    "inboxed",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "secret_key",
]


class Slow(ImapProvider):
    """A server that takes its time: the first send waits until the test lets it go."""

    def __init__(self) -> None:
        super().__init__()
        self.entered = asyncio.Event()
        self.go = asyncio.Event()
        self.calls = 0

    async def send(
        self, access: Access, raw: bytes, recipients: Sequence[str], *, thread: str | None
    ) -> None:
        self.calls += 1
        if self.calls == 1:
            self.entered.set()
            await self.go.wait()
        await super().send(access, raw, recipients, thread=thread)


async def _under_way(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    stubs: MailStubs,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[AsyncClient, dict[str, Any], Slow, "asyncio.Task[Any]"]:
    """A draft whose send is under way: committed `sending`, the provider not yet
    answered (a slow server; the call may take 30 s)."""
    async with real_db.database.session_factory() as session, session.begin():
        session.add(IntegrationSetting(org_id=real_db.org_id, mail_enabled=True))
    client, other = await make_real_client(), await make_real_client()
    await login(client, real_db.member_email)
    await login(other, real_db.member_email)
    r = await client.post(MAILBOXES, json=imap_body(stubs))
    assert r.status_code == 201, r.text
    box = r.json()["mailbox"]["id"]
    r = await client.post(drafts_of(box), json={"to": [BERTA], "subject": "Angebot"})
    assert r.status_code == 201, r.text
    draft = r.json()
    slow = Slow()
    monkeypatch.setitem(providers.PROVIDERS, "imap", slow)
    first = asyncio.create_task(
        client.post(f"{draft_url(draft['id'])}/send", json={"version": draft["version"]})
    )
    await asyncio.wait_for(slow.entered.wait(), 20)
    r = await other.get(draft_url(draft["id"]))
    assert r.status_code == 200 and r.json()["state"] == "sending"
    return other, r.json(), slow, first


async def test_r13_1_a_resend_while_the_send_is_still_under_way_sends_twice(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    mail_egress: MailStubs,
    secret_key: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R13-1: `sending` is both "the send is under way" and "its outcome is unknown".
    While the first send's provider call still runs (nothing lost, nothing unknown),
    "Erneut senden" at the version the draft shows passes `begin` and sends the mail a
    second time; the first then arrives too."""
    other, shown, slow, first = await _under_way(
        real_db, make_real_client, mail_egress, monkeypatch
    )
    r = await other.post(f"{draft_url(shown['id'])}/resend", json={"version": shown["version"]})
    slow.go.set()
    await first
    assert len(mail_egress.smtp["tls"].state.messages) == 1, r.text


async def test_r13_2_a_discard_while_the_send_is_under_way_leaves_a_sent_mail_without_a_trace(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    mail_egress: MailStubs,
    secret_key: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R13-2: a draft discarded while its send is under way goes out all the same;
    `finish` then writes nothing: the draft says `discarded` (and leaves every list),
    and no `mail.sent` is audited for a mail that was sent."""
    other, shown, slow, first = await _under_way(
        real_db, make_real_client, mail_egress, monkeypatch
    )
    r = await other.delete(f"{draft_url(shown['id'])}?version={shown['version']}")
    slow.go.set()
    await first
    assert len(mail_egress.smtp["tls"].state.messages) == 1  # it went out
    async with real_db.database.session_factory() as session:
        row = await session.scalar(select(MailDraft).where(MailDraft.id == uuid.UUID(shown["id"])))
        audited = list(
            await session.scalars(select(AuditLog).where(AuditLog.action == "mail.sent"))
        )
    assert row is not None
    assert r.status_code == 409 or (row.state == "sent" and len(audited) == 1), (
        r.status_code,
        row.state,
        len(audited),
    )


async def test_r13_3_sends_of_one_draft_count_once_toward_the_day(
    people: People, drafting: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R13-3: the day's count is the number of drafts whose `sending_at` lies in the
    last 24 hours, and a resend moves it. Two sends of one draft (both may have gone
    out) count as one, so a third send passes a limit of two."""
    monkeypatch.setattr(get_settings(), "mail_send_per_day", 2)
    drafting.stubs.smtp["tls"].state.modes.add("drop_after_data")
    unknown = await send(people.alice, await make_draft(people.alice, drafting.id))
    assert unknown["state"] == "unknown"  # R13-1: its own state since the fix
    again = await send(people.alice, unknown, again=True)
    assert again["state"] == "unknown"  # two sends began, the outcome of both unknown
    drafting.stubs.smtp["tls"].state.modes.clear()
    draft = await make_draft(people.alice, drafting.id)
    r = await people.alice.post(f"{draft_url(draft['id'])}/send", json={"version": 1})
    assert r.status_code == 429 and r.json()["error"]["code"] == "mail.send_limited", r.text
