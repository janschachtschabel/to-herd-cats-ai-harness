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
from tests.factories_mail import PrivateMail, private_mail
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

__all__ = [
    "_mail_stubs",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "private_mail",
    "secret_key",
    "taking",
]


async def test_the_ticket_event_carries_ids_only(
    people: People,
    taking: Taking,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
    private_mail: PrivateMail,
) -> None:
    remote = taking.box.put(private_mail.attached)
    caplog.set_level("DEBUG")
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    r = await into_thread(people.bob, taking.box, remote, taking.channel_id)
    assert r.status_code == 201, r.text
    r = await people.bob.get(f"/api/tickets/{taken['ticket_number']}")
    ticket = r.json()
    assert private_mail.subject in ticket["title"]
    for word in (private_mail.text, private_mail.sender, private_mail.attachment):
        assert word in ticket["description_md"]
    payloads = json.dumps(list(await session.scalars(select(EventOutbox.payload))))
    audits = list(await session.scalars(select(AuditLog)))
    every_audit = json.dumps([[a.action, a.details] for a in audits], default=str)
    for word in private_mail.words:
        assert word not in payloads
        assert word not in every_audit
        assert word not in caplog.text
    taken_over = [a for a in audits if a.action == "mail.taken_over"]
    assert len(taken_over) == 2
    for audit in taken_over:
        # quoted: a short IMAP id such as "7-1" may occur inside a random UUID
        assert json.dumps(remote) not in json.dumps(audit.details)
        assert set(audit.details) == {"mailbox_id", "space_id", "ticket_id", "message_id"}


async def test_who_reads_only_the_ticket_learns_nothing_of_the_mailbox(
    people: People, taking: Taking
) -> None:
    remote = taking.box.put(mime("Angebot", "Hallo"))
    taken = await take_ticket(people.bob, taking.box, remote, taking.space.id)
    r = await people.carol.get(refs_url(taken["ticket_number"]))
    text = r.text
    assert taking.box.id not in text
    assert json.dumps(remote) not in text  # quoted, as in a UUID "7-1" may occur
    assert r.headers["cache-control"] == "no-store"
