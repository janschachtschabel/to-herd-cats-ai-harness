"""SQL of send attempts (`mail_send_attempt`, review R13-3): one row per send begun, and
those of a mailbox counted from a moment (its row is held: two sends never both pass
the day's count, M11's lock order 3)."""

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.attempt_models import MailSendAttempt


class AttemptRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def add(self, mailbox_id: uuid.UUID, at: datetime) -> None:
        self.session.add(MailSendAttempt(org_id=self.org_id, mailbox_id=mailbox_id, at=at))
        await self.session.flush()

    async def since(self, mailbox_id: uuid.UUID, since: datetime) -> tuple[int, datetime | None]:
        """Sends begun at or after `since`, whatever came of them (an unknown outcome
        and a resend count, decision 15), and when the first of them began."""
        stmt = select(func.count(), func.min(MailSendAttempt.at)).where(
            MailSendAttempt.org_id == self.org_id,
            MailSendAttempt.mailbox_id == mailbox_id,
            MailSendAttempt.at >= since,
        )
        count, oldest = (await self.session.execute(stmt)).one()
        return int(count), oldest
