"""The private path of the intake (plan M11 task 15b, I1): a team mailbox's mail reaches
its ticket's description, or its thread's message, alone; the outbox, the audit, the
log, notifications and metric labels carry ids, codes and counts only, also when a mail
fails or is refused."""

import json
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DataError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.outbox import EventOutbox
from app.modules.audit.models import AuditLog
from app.modules.mail import intake as intake_module
from app.modules.messaging.models import Message
from app.modules.messaging.notification_models import Notification
from tests.factories_mail import PrivateMail, private_mail
from tests.factories_mail_loop import Intake, incoming, intake, tickets
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)

__all__ = [
    "_mail_stubs",
    "intake",
    "mail_egress",
    "mail_stubs",
    "mailing",
    "private_mail",
    "secret_key",
    "taking",
]


def _labels() -> str:
    return json.dumps(
        [s.labels for metric in REGISTRY.collect() for s in metric.samples], default=str
    )


async def _everywhere_else(session: AsyncSession) -> str:
    payloads = list(await session.scalars(select(EventOutbox.payload)))
    audits = [[a.action, a.details] for a in await session.scalars(select(AuditLog))]
    notices = [
        {k: str(v) for k, v in vars(n).items() if not k.startswith("_")}
        for n in await session.scalars(select(Notification))
    ]
    return json.dumps([payloads, audits, notices], default=str) + _labels()


async def test_a_private_mail_and_its_reply_reach_the_ticket_and_its_thread_alone(
    intake: Intake,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
    private_mail: PrivateMail,
) -> None:
    caplog.set_level("DEBUG")
    intake.put(private_mail.attached)
    reply = incoming(
        2,
        subject=f"Re: {private_mail.subject}",
        sender=f"Geheim <{private_mail.sender}>",
        in_reply_to="<geheim@example.test>",
        body=private_mail.text,
    )
    assert await intake.round(session) == ["ticket"]
    intake.put(reply)
    intake.clock.advance(timedelta(minutes=10))
    assert await intake.round(session) == ["reply"]

    (made,) = await tickets(session, intake.taking.space.id)
    assert private_mail.subject in made.title
    for word in (private_mail.text, private_mail.sender, private_mail.attachment):
        assert word in made.description_md
    bodies = [m.body_md for m in await session.scalars(select(Message))]
    assert any(private_mail.text in body for body in bodies)

    elsewhere = await _everywhere_else(session)
    for word in private_mail.words:
        assert word not in elsewhere
        assert word not in caplog.text


async def test_a_refused_private_mail_logs_its_code_only(
    intake: Intake,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
    private_mail: PrivateMail,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level("DEBUG")

    async def refused(*args: object, **kwargs: object) -> object:
        raise DataError(private_mail.subject, None, Exception(private_mail.text))

    monkeypatch.setattr(intake_module, "take", refused)
    intake.put(private_mail.attached)
    for _ in range(4):
        await intake.round(session)
        intake.clock.advance(timedelta(minutes=10))
    assert "skipped" in intake.counted
    assert "mail.intake_refused" in caplog.text
    elsewhere = await _everywhere_else(session)
    for word in private_mail.words:
        assert word not in elsewhere
        assert word not in caplog.text
