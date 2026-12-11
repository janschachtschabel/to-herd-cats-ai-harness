"""Sending on the committed database (plan M11 decision 15, I7, task 13): the draft is
`sending`, committed, before the provider is asked; a send whose answer is lost is
never repeated on its own, and resent only once no send can still be running for it
(`SEND_STALE`, review R13-1); two sends of one draft send once; two sessions never both
pass the day's limit (judged under the mailbox's row lock, M11's lock order 3)."""

import asyncio
import uuid
from collections.abc import Sequence
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.config import get_settings
from app.modules.integrations.models import IntegrationSetting
from app.modules.mail import providers, sending
from app.modules.mail.draft_models import SEND_STALE, MailDraft
from app.modules.mail.models import Mailbox
from app.modules.mail.provider import Access
from app.modules.mail.wire.imap_provider import ImapProvider
from tests.factories import login
from tests.factories_drafts import BERTA, draft_clock, draft_url, drafts_of
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import (
    MAILBOXES,
    _mail_stubs,
    imap_body,
    mail_egress,
    mail_stubs,
    secret_key,
)
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks
from tests.support.clock import SettableClock

__all__ = ["_mail_stubs", "draft_clock", "mail_egress", "mail_stubs", "secret_key"]


async def _ready(
    real_db: RealDb, make_real_client: MakeRealClient, stubs: MailStubs
) -> tuple[AsyncClient, str]:
    async with real_db.database.session_factory() as session, session.begin():
        session.add(IntegrationSetting(org_id=real_db.org_id, mail_enabled=True))
    client = await make_real_client()
    await login(client, real_db.member_email)
    r = await client.post(MAILBOXES, json=imap_body(stubs))
    assert r.status_code == 201, r.text
    return client, str(r.json()["mailbox"]["id"])


async def _draft(client: AsyncClient, mailbox_id: str) -> dict[str, Any]:
    r = await client.post(drafts_of(mailbox_id), json={"to": [BERTA], "subject": "Angebot"})
    assert r.status_code == 201, r.text
    found: dict[str, Any] = r.json()
    return found


def _send(client: AsyncClient, draft: dict[str, Any], verb: str = "send") -> Any:
    return client.post(f"{draft_url(draft['id'])}/{verb}", json={"version": draft["version"]})


async def _row(real_db: RealDb, draft_id: object) -> MailDraft:
    async with real_db.database.session_factory() as session:
        found = await session.scalar(
            select(MailDraft).where(MailDraft.id == uuid.UUID(str(draft_id)))
        )
    assert found is not None
    return found


async def test_a_draft_is_marked_sending_before_anything_is_sent(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    mail_egress: MailStubs,
    secret_key: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, box = await _ready(real_db, make_real_client, mail_egress)
    draft = await _draft(client, box)
    seen: list[tuple[str, int]] = []

    class Watching(ImapProvider):
        async def send(
            self, access: Access, raw: bytes, recipients: Sequence[str], *, thread: str | None
        ) -> None:
            row = await _row(real_db, draft["id"])  # another connection: only what is committed
            seen.append((row.state, row.version))
            await super().send(access, raw, recipients, thread=thread)

    monkeypatch.setitem(providers.PROVIDERS, "imap", Watching())
    r = await _send(client, draft)
    assert r.status_code == 200 and r.json()["state"] == "sent"
    assert seen == [("sending", 2)]


async def test_a_lost_send_is_never_repeated_on_its_own(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    mail_egress: MailStubs,
    secret_key: None,
    monkeypatch: pytest.MonkeyPatch,
    draft_clock: SettableClock,
) -> None:
    client, box = await _ready(real_db, make_real_client, mail_egress)
    draft = await _draft(client, box)
    real_finish = sending.finish

    async def lost(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("the worker went away between the send and its record")

    monkeypatch.setattr(sending, "finish", lost)
    r = await _send(client, draft)
    assert r.status_code == 500
    row = await _row(real_db, draft["id"])
    assert (row.state, row.version) == ("sending", 2)  # the send began; nobody knows more
    monkeypatch.setattr(sending, "finish", real_finish)
    r = await _send(client, {"id": draft["id"], "version": 2})
    assert r.status_code == 409 and r.json()["error"]["code"] == "mail.draft_state"
    assert len(mail_egress.smtp["tls"].state.messages) == 1  # not sent again on its own
    r = await _send(client, {"id": draft["id"], "version": 2}, "resend")
    assert r.status_code == 409  # as far as anyone knows, the send still runs
    assert r.json()["error"]["details"] == {"state": "sending"}
    draft_clock.advance(SEND_STALE)
    r = await client.get(draft_url(draft["id"]))
    assert (r.json()["state"], r.json()["version"]) == ("unknown", 2)  # no send runs now
    r = await _send(client, {"id": draft["id"], "version": 2}, "resend")
    assert r.status_code == 200 and r.json()["state"] == "sent"
    texts = [text for (_, _, text) in mail_egress.smtp["tls"].state.messages]
    assert len(texts) == 2
    marked = f"Message-ID: {row.message_id}".encode()
    assert all(marked in text for text in texts)  # the same mail, said so to its readers


async def _held(real_db: RealDb, box: str) -> Any:
    """A session holding the mailbox's row (the requests then queue behind it)."""
    holder = real_db.database.session_factory()
    await holder.begin()
    await holder.execute(select(Mailbox.id).where(Mailbox.id == uuid.UUID(box)).with_for_update())
    return holder


async def test_two_sends_of_one_draft_send_once(
    real_db: RealDb, make_real_client: MakeRealClient, mail_egress: MailStubs, secret_key: None
) -> None:
    client, box = await _ready(real_db, make_real_client, mail_egress)
    other = await make_real_client()
    await login(other, real_db.member_email)
    draft = await _draft(client, box)
    holder = await _held(real_db, box)
    try:
        sends = [asyncio.create_task(_send(c, draft)) for c in (client, other)]
        await waiting_for_locks(real_db, 2)
    finally:
        await holder.rollback()
        await holder.close()
    answers = await asyncio.gather(*sends)
    assert sorted(r.status_code for r in answers) == [200, 409]
    refused = next(r for r in answers if r.status_code == 409)
    assert refused.json()["error"]["code"] in ("mail.draft_version_conflict", "mail.draft_state")
    assert len(mail_egress.smtp["tls"].state.messages) == 1


async def test_two_sessions_cannot_both_pass_the_daily_limit(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    mail_egress: MailStubs,
    secret_key: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(get_settings(), "mail_send_per_day", 1)
    client, box = await _ready(real_db, make_real_client, mail_egress)
    other = await make_real_client()
    await login(other, real_db.member_email)
    first, second = await _draft(client, box), await _draft(client, box)
    holder = await _held(real_db, box)
    try:
        sends = [
            asyncio.create_task(_send(client, first)),
            asyncio.create_task(_send(other, second)),
        ]
        await waiting_for_locks(real_db, 2)
    finally:
        await holder.rollback()
        await holder.close()
    answers = await asyncio.gather(*sends)
    assert sorted(r.status_code for r in answers) == [200, 429]
    limited = next(r for r in answers if r.status_code == 429)
    assert limited.json()["error"]["code"] == "mail.send_limited"
    assert len(mail_egress.smtp["tls"].state.messages) == 1
