"""SQL of drafts (`mail_draft`, plan M11 task 13): one organisation's rows, read and
locked (always after their mailbox's row: M11's lock order 3), the open ones counted,
whether a send is running, the lists newest first. Sends are counted by
`attempt_repository.py` (review R13-3)."""

import uuid
from datetime import datetime

from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import PrincipalType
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
        """Open drafts (draft, failed, sending, unknown) of the mailbox; its row is held."""
        stmt = select(func.count()).where(
            MailDraft.mailbox_id == mailbox_id, MailDraft.state.in_([s.value for s in OPEN])
        )
        return int(await self.session.scalar(stmt) or 0)

    async def of_run(self, run_id: uuid.UUID) -> int:
        """How many drafts an agent's run wrote (task 19's per-run cap)."""
        stmt = select(func.count()).where(
            MailDraft.org_id == self.org_id, MailDraft.run_id == run_id
        )
        return int(await self.session.scalar(stmt) or 0)

    async def agents_mailed(self, mailbox_id: uuid.UUID, since: datetime) -> list[str]:
        """The addresses agents mailed from the mailbox after `since`, one entry a mail
        (at most a day's sends: `HERD_MAIL_SEND_PER_DAY`)."""
        stmt = select(MailDraft.to, MailDraft.cc).where(
            MailDraft.mailbox_id == mailbox_id,
            MailDraft.sending_at > since,
            MailDraft.author_type == PrincipalType.AGENT.value,
        )
        return [p["address"] for to, cc in await self.session.execute(stmt) for p in (*to, *cc)]

    async def any_sending(self, mailbox_id: uuid.UUID, since: datetime) -> bool:
        """Whether a send of the mailbox may still be running: a `sending` draft whose
        send began after `since` (an older one is stale, `draft_models.SEND_STALE`)."""
        stmt = select(
            exists().where(
                MailDraft.mailbox_id == mailbox_id,
                MailDraft.state == DraftState.SENDING.value,
                MailDraft.sending_at > since,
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
