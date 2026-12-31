"""How many mails agents may send one address without anyone's release (design
2026-12-30, S10): fewer than `SAME_RECIPIENT` within a day, so two machines that answer
each other stop there. Judged before the release gate (`agents/toolbox/mail_send_tool.py`)
and again under the mailbox's lock (`sending.begin`), where sends of other runs count."""

import uuid
from collections import Counter
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.mail.draft_models import MailDraft
from app.modules.mail.draft_repository import DraftRepository

SAME_RECIPIENT = 3
DAY = timedelta(hours=24)


async def within(session: AsyncSession, org_id: uuid.UUID, draft: MailDraft, now: datetime) -> bool:
    mailed = await DraftRepository(session, org_id).agents_mailed(draft.mailbox_id, now - DAY)
    had = Counter(address.casefold() for address in mailed)
    return all(had[p["address"].casefold()] < SAME_RECIPIENT for p in (*draft.to, *draft.cc))
