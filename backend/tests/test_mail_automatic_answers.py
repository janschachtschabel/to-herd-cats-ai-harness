"""An out-of-office answer is filed, and wakes no `mail.received` rule."""

from datetime import timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.automations.event_rules import _says_nothing
from app.modules.mail.mime import reading
from tests.factories_mail_loop import Intake, incoming, intake
from tests.factories_takeover import (
    _mail_stubs,
    mail_egress,
    mail_stubs,
    mailing,
    secret_key,
    taking,
)
from tests.factories_writing import events

__all__ = ["_mail_stubs", "intake", "mail_egress", "mail_stubs", "mailing", "secret_key", "taking"]


async def test_an_automatic_answer_wakes_no_rule(intake: Intake, session: AsyncSession) -> None:
    intake.put(incoming(1))
    await intake.round(session)
    intake.clock.advance(timedelta(minutes=10))
    before = len(await events(session, "mail.received"))
    auto = incoming(2, subject="Abwesend", in_reply_to="<in-1@example.test>")
    intake.put(b"Auto-Submitted: auto-replied\r\nPrecedence: bulk\r\n" + auto)
    assert await intake.round(session) == ["reply"]
    after = await events(session, "mail.received")
    assert len(after) == before


async def test_a_ticket_made_of_an_automatic_answer_wakes_no_rule(
    intake: Intake, session: AsyncSession
) -> None:
    intake.put(b"Auto-Submitted: auto-replied (vacation)\r\n" + incoming(1))
    intake.put(incoming(2))
    assert await intake.round(session) == ["ticket", "ticket"]
    made = await events(session, "ticket.created")
    assert sorted(_says_nothing(e) for e in made) == [False, True]


@pytest.mark.parametrize(
    ("head", "automatic"),
    [
        (b"Auto-Submitted: auto-replied (vacation)", True),
        (b"Auto-Submitted: (by rule) Auto-Replied; owner-email=a@example.test", True),
        (b"Content-Type: multipart/report (dsn); boundary=x", True),
        (b"Auto-Submitted: auto-generated", False),
        (b"Auto-Submitted: no", False),
    ],
)
def test_what_counts_as_automatic(head: bytes, automatic: bool) -> None:
    mail = reading.read(head + b"\r\nFrom: a@example.test\r\n\r\nx", text_limit=100, complete=True)
    assert mail.automatic is automatic
