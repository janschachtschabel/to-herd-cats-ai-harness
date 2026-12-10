"""Rows of the mail tables for the retention test (`test_retention_upkeep.py`, review M11
task 13, F13-1): a draft discarded at a moment, and a send's attempt begun at one, each
in a Gmail mailbox of the person (no connector: nothing is asked)."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import Base
from app.modules.mail.attempt_models import MailSendAttempt
from app.modules.mail.draft_models import DraftState, MailDraft
from app.modules.mail.models import Mailbox, MailboxKind
from app.modules.orgs.models import Organization
from app.modules.users.models import User


async def _mailbox(session: AsyncSession, org: Organization, user: User) -> Mailbox:
    box = Mailbox(
        org_id=org.id,
        owner_id=user.id,
        kind=MailboxKind.GMAIL.value,
        address="anna@example.test",
        label="Post",
    )
    session.add(box)
    await session.flush()
    return box


async def ended_draft(session: AsyncSession, org: Organization, user: User, at: datetime) -> Base:
    """A draft discarded at `at`."""
    box = await _mailbox(session, org, user)
    return MailDraft(
        org_id=org.id,
        mailbox_id=box.id,
        author_type="user",
        author_id=user.id,
        to=[],
        cc=[],
        subject="",
        text="",
        references=[],
        message_id=f"<{uuid.uuid4()}@example.test>",
        state=DraftState.DISCARDED.value,
        ended_at=at,
    )


async def attempt(session: AsyncSession, org: Organization, user: User, at: datetime) -> Base:
    """A send begun at `at`."""
    box = await _mailbox(session, org, user)
    return MailSendAttempt(org_id=org.id, mailbox_id=box.id, at=at)
