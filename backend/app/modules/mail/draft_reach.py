"""Who reaches a mailbox's drafts (plan M11 task 13, decision 15).

- A personal mailbox's drafts are its person's alone, while she holds `mail.connect`
  (as `access.for_use`); a team mailbox's are every holder of `mail.send` in its space
  now (`access.reached`: an admin without a membership is audited). Anyone else gets
  404: a mailbox like an unknown one (`mailbox.not_found`), a draft like an unknown
  draft (`mail.draft_not_found`).
- `lock=True` takes the mailbox's row, then the draft's (M11's lock order 3: sends,
  the limits and the count of open drafts are judged under the mailbox's lock).
- `CLOCK`: the moments drafts write (`sending_at`, `ended_at`); tests set it."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.errors import NotFound
from app.modules.mail import access
from app.modules.mail.draft_models import MailDraft
from app.modules.mail.draft_repository import DraftRepository
from app.modules.mail.mailbox_rules import lock_reached
from app.modules.mail.models import Mailbox
from app.modules.mail.repository import MailboxRepository

NOT_FOUND = "mail.draft_not_found"
CLOCK: Clock = SYSTEM_CLOCK


async def mailbox_for(
    session: AsyncSession, actor: Actor, mailbox_id: uuid.UUID, *, lock: bool = False
) -> Mailbox:
    box = await MailboxRepository(session, actor.org_id).get(mailbox_id)
    box = await access.reached(session, actor, box, Action.MAIL_SEND)
    if box.owner_id is not None and not await can(session, actor, Action.MAIL_CONNECT):
        raise NotFound(code=access.NOT_FOUND)  # her own only while she may connect
    if lock:
        box = await lock_reached(session, actor, mailbox_id)
    return box


async def draft_for(
    session: AsyncSession, actor: Actor, draft_id: uuid.UUID, *, lock: bool = False
) -> tuple[Mailbox, MailDraft]:
    drafts = DraftRepository(session, actor.org_id)
    found = await drafts.get(draft_id)
    if found is None:
        raise NotFound(code=NOT_FOUND)
    try:
        box = await mailbox_for(session, actor, found.mailbox_id, lock=lock)
    except NotFound:
        raise NotFound(code=NOT_FOUND) from None
    if lock:
        found = await drafts.get(draft_id, lock=True)
        if found is None:  # discarded with its mailbox meanwhile
            raise NotFound(code=NOT_FOUND)
    return box, found
