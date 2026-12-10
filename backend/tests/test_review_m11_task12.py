"""Review of M11 Task 12 (the inbox): each test proves one finding of
`.superpowers/sdd/m11/review-task-12.md` and is red on the reviewed head for the reason
its docstring names."""

import uuid
from datetime import timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.clock import SYSTEM_CLOCK
from app.core.config import get_settings
from app.modules.mail import backoff, gate, inbox
from app.modules.mail.mime.reading import ReadMail
from app.modules.mail.provider import Fetched, MailFailed, Throttled
from tests.factories_dms import People
from tests.factories_inbox import (
    Inboxed,
    _mail_stubs,
    inboxed,
    mail_egress,
    mail_stubs,
    mailing,
    message,
    mime,
    secret_key,
)
from tests.factories_mailboxes import row

__all__ = ["_mail_stubs", "inboxed", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def test_r12_1_an_answer_to_a_call_begun_before_keeps_the_providers_wait(
    session: AsyncSession, people: People, inboxed: Inboxed
) -> None:
    """R12-1: two calls of one mailbox run at once (the gate admits two). One is told to
    wait ten minutes; the other, begun before, is answered a moment later. Its
    `after_call` clears `not_before`, so the provider is asked again at once."""
    box, now = uuid.UUID(inboxed.id), SYSTEM_CLOCK.now()
    stored = await row(session, inboxed.id)
    assert stored is not None
    route = stored.route_version
    await backoff.after_call(session, box, Throttled(600), now, route_version=route)
    await backoff.after_call(session, box, None, now + timedelta(seconds=1), route_version=route)
    with pytest.raises(backoff.BackingOff):
        await backoff.before_call(session, box, now + timedelta(seconds=2))


async def test_r12_1_an_answer_to_a_call_begun_before_keeps_the_rest_after_three_timeouts(
    session: AsyncSession, people: People, inboxed: Inboxed
) -> None:
    """R12-1, the short circuit: the third timeout in a row sets the minute's rest; a
    call begun before it that fails for its own request (a mail gone) lifts it."""
    box, now = uuid.UUID(inboxed.id), SYSTEM_CLOCK.now()
    stored = await row(session, inboxed.id)
    assert stored is not None
    route = stored.route_version
    for _ in range(3):
        await backoff.after_call(session, box, MailFailed("mail.timeout"), now, route_version=route)
    gone = MailFailed("mail.not_found")
    await backoff.after_call(session, box, gone, now + timedelta(seconds=1), route_version=route)
    with pytest.raises(backoff.BackingOff):
        await backoff.before_call(session, box, now + timedelta(seconds=2))


async def test_r12_2_a_persons_share_of_the_gate_covers_the_reading_child(
    people: People, inboxed: Inboxed, monkeypatch: pytest.MonkeyPatch
) -> None:
    """R12-2: the gate's two-per-person share ends with the provider call; the reader's
    child (two per process, up to the CPU limit each) runs outside it, so one person's
    requests can hold every child."""
    remote_id = inboxed.put(mime("Hallo", "Text"))
    alice = people.users["alice"].id
    held: list[int] = []
    real = inbox.read_bounded

    async def watching(raw: bytes, settings: Any, *, complete: bool) -> ReadMail:
        held.append(gate.gate()._held[("person", alice)])
        return await real(raw, settings, complete=complete)

    monkeypatch.setattr(inbox, "read_bounded", watching)
    r = await people.alice.get(message(inboxed.id, remote_id))
    assert r.status_code == 200, r.text
    assert held == [1]  # her share is still taken while the child reads


async def test_r12_3_a_mail_shown_by_its_head_alone_lists_no_attachment() -> None:
    """R12-3: Gmail's `fetch_text` answers every mail beyond the text budget by its head
    alone (`complete` False). Read, a multipart head without a body counts as one
    attachment (`multipart/mixed`, no name, 0 bytes) with index 0, the index of the
    mail's real first attachment."""
    head = (
        b"From: Berta <berta@example.test>\r\nSubject: Fotos\r\nMIME-Version: 1.0\r\n"
        b'Content-Type: multipart/mixed; boundary="g"\r\n\r\n'
    )
    mail = await inbox.shown(Fetched(head, False, 3 * 1024 * 1024), get_settings())
    assert (mail.subject, mail.truncated, mail.attachments_complete) == ("Fotos", True, False)
    assert mail.attachments == ()
