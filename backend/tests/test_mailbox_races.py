"""Mailboxes on the committed database (plan M11 task 11): two requests never both make
a person's fourth mailbox (counted again under the advisory lock `mailboxes:<id>` after
the servers answered), and an admin who uses a team mailbox of a space she is no member
of is audited (`access.require`), in the request's own committed transaction."""

import asyncio
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action
from app.core.principal import Principal
from app.modules.audit.models import ADMIN_ACCESS, AuditLog
from app.modules.connectors.models import Purpose
from app.modules.integrations.models import IntegrationSetting
from app.modules.mail import access
from app.modules.mail.models import MAX_PERSONAL, Mailbox, MailboxState
from app.modules.spaces.models import Space, SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from app.modules.users.models import User
from tests.factories import login
from tests.factories_calendar import actor_of
from tests.factories_integrations import space_connector
from tests.factories_mail import MailStubs
from tests.factories_mailboxes import (
    MAILBOXES,
    _mail_stubs,
    imap_body,
    mail_egress,
    mail_stubs,
    secret_key,
)
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks

__all__ = ["_mail_stubs", "mail_egress", "mail_stubs", "secret_key"]


async def _people(session: AsyncSession, real_db: RealDb) -> tuple[User, User]:
    owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
    member = await session.scalar(select(User).where(User.email == real_db.member_email))
    assert owner is not None and member is not None
    return owner, member


def _box(user: User, **fields: Any) -> Mailbox:
    values: dict[str, Any] = {
        "org_id": user.org_id,
        "owner_id": user.id,
        "kind": "imap",
        "address": "anna@example.test",
        "label": "Anna",
        "username": "anna@example.test",
        "imap_host": "imap.test",
        "imap_port": 993,
        "imap_security": "tls",
        "smtp_host": "smtp.test",
        "smtp_port": 465,
        "smtp_security": "tls",
        "state": MailboxState.ACTIVE.value,
    }
    values.update(fields)
    return Mailbox(**values)


async def test_two_sessions_cannot_both_make_the_fourth_mailbox(
    real_db: RealDb, make_real_client: MakeRealClient, mail_egress: MailStubs, secret_key: None
) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        _, member = await _people(session, real_db)
        session.add(IntegrationSetting(org_id=real_db.org_id, mail_enabled=True))
        for _ in range(MAX_PERSONAL - 1):
            session.add(_box(member))
    clients = [await make_real_client() for _ in range(2)]
    for client in clients:
        await login(client, real_db.member_email)
    body = imap_body(mail_egress)
    async with real_db.database.session_factory() as holder, holder.begin():
        key = f"mailboxes:{member.id}"
        await holder.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0))))
        made = [asyncio.create_task(c.post(MAILBOXES, json=body)) for c in clients]
        await waiting_for_locks(real_db, 2)  # both asked the servers and wait to store
    answers = await asyncio.gather(*made)
    assert sorted(r.status_code for r in answers) == [201, 409]
    refused = next(r for r in answers if r.status_code == 409)
    assert refused.json()["error"]["code"] == "mailbox.limit"
    async with real_db.database.session_factory() as session:
        count = await session.scalar(select(func.count()).where(Mailbox.owner_id == member.id))
        assert count == MAX_PERSONAL


async def test_an_admin_using_a_team_mailbox_she_is_no_member_of_is_audited(
    real_db: RealDb, secret_key: None
) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        owner, member = await _people(session, real_db)
        session.add(IntegrationSetting(org_id=real_db.org_id, mail_enabled=True))
        await session.flush()
        team = await SpaceRepository(session).add(
            Space(org_id=member.org_id, kind=SpaceKind.TEAM, name="Team")
        )
        await SpaceRepository(session).set_member(
            team.id, Principal.user(member.id), SpaceRole.MODERATOR
        )
        connector = await space_connector(session, member, team.id, Purpose.MAIL)
        box = _box(member, owner_id=None, space_id=team.id, connector_id=connector.id)
        session.add(box)
    for user, audited in ((member, 0), (owner, 1)):
        async with real_db.database.session_factory() as session, session.begin():
            actor = await actor_of(session, user)
            ref, _ = await access.for_use(session, actor, box.id, Action.MAIL_READ)
            assert ref.id == box.id
        async with real_db.database.session_factory() as session:
            entries = await session.scalars(
                select(AuditLog).where(
                    AuditLog.action == ADMIN_ACCESS, AuditLog.target_id == team.id
                )
            )
            assert [e.actor_id for e in entries] == [owner.id] * audited
