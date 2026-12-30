"""An out-of-office answer is filed, and wakes no `mail.received` rule."""

from sqlalchemy.ext.asyncio import AsyncSession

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
    from datetime import timedelta

    intake.clock.advance(timedelta(minutes=10))
    before = len(await events(session, "mail.received"))
    auto = incoming(2, subject="Abwesend", in_reply_to="<in-1@example.test>")
    intake.put(b"Auto-Submitted: auto-replied\r\nPrecedence: bulk\r\n" + auto)
    assert await intake.round(session) == ["reply"]
    after = await events(session, "mail.received")
    assert len(after) == before
