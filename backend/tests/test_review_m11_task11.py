"""Review of M11 task 11 (mailboxes), proofs of its findings:

- R11-2: "Prüfen" asks the servers and resumes a mailbox paused by failures while the
  organisation's mail switch is off (decision 5: off means existing ones rest).
- R11-3: an address longer than a label (120) connected without a label breaks the
  label's check after the servers were asked.
- R11-4: "Neu verbinden" of a Gmail mailbox locks the mailbox before the switch, against
  M11's lock order (switch first): it deadlocks with the switch being turned off.
"""

import asyncio
import uuid

from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.modules.integrations.models import IntegrationSetting
from app.modules.integrations.repository import IntegrationSettingRepository
from app.modules.mail import ending
from app.modules.mail.mailbox_changes import MailboxChanges
from app.modules.mail.models import Mailbox, MailboxState, PauseCode
from app.modules.mail.schemas import MailboxReconnectIn
from app.modules.users.models import User
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_integrations import switch_on
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import (
    _mail_stubs,
    connect_imap,
    mail_egress,
    mail_stubs,
    mailing,
    of,
    row,
    secret_key,
)
from tests.real_db import RealDb, waiting_for_locks

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "mailing", "secret_key"]


async def test_checking_never_resumes_a_mailbox_while_the_switch_is_off(
    people: People, mailing: MailStubs, session: AsyncSession
) -> None:
    box = await connect_imap(people.alice, mailing)
    stored = await row(session, box["id"])
    assert stored is not None
    stored.state, stored.pause_code = MailboxState.PAUSED, PauseCode.FAILURES
    await session.flush()
    await switch_on(people.admin, drive=None, mail=False)
    asked = len(mailing.imap["tls"].state.commands())
    r = await people.alice.post(f"{of(box['id'])}/check")
    kept = await row(session, box["id"])
    assert kept is not None
    assert kept.shown_state == "paused", (r.status_code, kept.state)  # mail is off
    assert len(mailing.imap["tls"].state.commands()) == asked  # and no server is asked


async def test_a_long_address_connects_without_a_label(people: People, mailing: MailStubs) -> None:
    address = f"{'a' * 64}@{'b' * 60}.example.test"  # 138 characters, a valid address
    box = await connect_imap(people.alice, mailing, address=address)
    assert box["address"] == address and 1 <= len(box["label"]) <= 120


async def test_reconnecting_gmail_takes_the_switch_before_the_mailbox(
    real_db: RealDb,
) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
        member = await session.scalar(select(User).where(User.email == real_db.member_email))
        assert owner is not None and member is not None
        session.add(IntegrationSetting(org_id=real_db.org_id, mail_enabled=True))
        box = Mailbox(
            org_id=member.org_id,
            owner_id=member.id,
            kind="gmail",
            address="anna@example.test",
            label="Gmail",
            file_sent=False,
            state=MailboxState.ACTIVE.value,
        )
        session.add(box)
    body = MailboxReconnectIn(version=1, oauth_client_id=uuid.uuid4())

    async def reconnect() -> BaseException | None:
        async with real_db.database.session_factory() as mine:
            try:
                actor = await actor_of(mine, member)
                await MailboxChanges(mine).reconnect(actor, None, box.id, body)
            except (AppError, DBAPIError) as failed:
                await mine.rollback()
                return failed
            await mine.rollback()
            return None

    async with real_db.database.session_factory() as admin:
        actor = await actor_of(admin, owner)
        setting = await IntegrationSettingRepository(admin, owner.org_id).lock()
        setting.mail_enabled = False  # the switch's own change holds it FOR UPDATE
        task = asyncio.create_task(reconnect())
        await waiting_for_locks(real_db, 1)  # the reconnect waits for the switch
        try:
            await ending.pause(admin, actor, PauseCode.SWITCH_OFF)  # then its mailboxes
            await admin.commit()
            paused: BaseException | None = None
        except DBAPIError as failed:
            await admin.rollback()
            paused = failed
        answered = await task
    for failed in (paused, answered):
        assert "deadlock" not in str(failed).lower(), failed
    assert isinstance(answered, AppError) and answered.status_code == 403  # mail is off
