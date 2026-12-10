"""The private path of a mail taken over (plan M11 task 14, I1): the mail's text,
subject, sender and attachment names reach the ticket's description and the message
alone; the outbox, the audit and the log carry ids, codes and counts only; who reads
the ticket without the mailbox never learns where the mail lies."""

import json

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventOutbox
from app.modules.audit.models import AuditLog
from tests.factories_dms import People
from tests.factories_inbox import mime
from tests.factories_takeover import (
    Taking,
    _mail_stubs,
    into_thread,
    mail_egress,
    mail_stubs,
    mailing,
    refs_url,
    secret_key,
    take_ticket,
    taking,
)

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]

SECRET = "Geheimprojekt-Zebra"


async def test_the_ticket_event_carries_ids_only(
    people: People, taking: Taking, session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    raw = mime(f"Betreff {SECRET}", f"Text {SECRET}", sender=f"{SECRET} <z@example.test>")
    remote = taking.box.put(raw)
    caplog.set_level("DEBUG")
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    r = await into_thread(people.bob, taking.box, remote, taking.channel_id)
    assert r.status_code == 201, r.text
    r = await people.bob.get(f"/api/tickets/{taken['ticket_number']}")
    assert SECRET in r.json()["title"] and SECRET in r.json()["description_md"]
    payloads = list(await session.scalars(select(EventOutbox.payload)))
    assert payloads and SECRET not in json.dumps(payloads)
    audits = list(
        await session.scalars(select(AuditLog).where(AuditLog.action == "mail.taken_over"))
    )
    assert len(audits) == 2
    for audit in audits:
        assert SECRET not in json.dumps(audit.details)
        assert remote not in json.dumps(audit.details)  # not even where it lies
        assert set(audit.details) == {"mailbox_id", "space_id", "ticket_id", "message_id"}
    assert SECRET not in caplog.text


async def test_who_reads_only_the_ticket_learns_nothing_of_the_mailbox(
    people: People, taking: Taking
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    r = await people.carol.get(refs_url(taken["ticket_number"]))
    text = r.text
    assert taking.box.id not in text and remote not in text
    assert r.headers["cache-control"] == "no-store"
