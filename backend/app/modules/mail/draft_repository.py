"""SQL of drafts (`mail_draft`, plan M11 task 13): one organisation's rows, read and
locked (always after their mailbox's row: M11's lock order 3), the open ones counted,
the sends of a mailbox counted from a moment, the lists newest first."""

import uuid
from datetime import datetime

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.draft_models import OPEN, DraftState, MailDraft


class DraftRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def add(self, draft: MailDraft) -> MailDraft:
        self.session.add(draft)
        await self.session.flush()
        return draft

    async def get(self, draft_id: uuid.UUID, *, lock: bool = False) -> MailDraft | None:
        stmt = select(MailDraft).where(MailDraft.org_id == self.org_id, MailDraft.id == draft_id)
        if lock:
            stmt = stmt.with_for_update()
        return await self.session.scalar(stmt.execution_options(populate_existing=True))

    async def open_count(self, mailbox_id: uuid.UUID) -> int:
        """Open drafts (draft, failed, sending) of the mailbox; its row is held."""
        stmt = select(func.count()).where(
            MailDraft.mailbox_id == mailbox_id, MailDraft.state.in_([s.value for s in OPEN])
        )
        return int(await self.session.scalar(stmt) or 0)

    async def sends_since(
        self, mailbox_id: uuid.UUID, since: datetime
    ) -> tuple[int, datetime | None]:
        """Sends that began at or after `since`, whatever came of them (an unknown
        outcome counts, decision 15), and when the first of them began; the mailbox's
        row is held."""
        stmt = select(func.count(), func.min(MailDraft.sending_at)).where(
            MailDraft.mailbox_id == mailbox_id, MailDraft.sending_at >= since
        )
        count, oldest = (await self.session.execute(stmt)).one()
        return int(count), oldest

    async def any_sending(self, mailbox_id: uuid.UUID) -> bool:
        stmt = select(
            exists().where(
                MailDraft.mailbox_id == mailbox_id, MailDraft.state == DraftState.SENDING.value
            )
        )
        return bool(await self.session.scalar(stmt))

    async def page(
        self, mailbox_id: uuid.UUID, before: uuid.UUID | None, limit: int
    ) -> list[MailDraft]:
        """The mailbox's drafts but the discarded, newest first (UUIDv7 ids), `limit`
        of them after `before`."""
        stmt = select(MailDraft).where(
            MailDraft.org_id == self.org_id,
            MailDraft.mailbox_id == mailbox_id,
            MailDraft.state != DraftState.DISCARDED.value,
        )
        if before is not None:
            stmt = stmt.where(MailDraft.id < before)
        return list(await self.session.scalars(stmt.order_by(MailDraft.id.desc()).limit(limit)))
