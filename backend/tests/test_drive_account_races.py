"""Drive connections on the committed database (plan M11 task 3): two requests never
both make a person's connection beyond `MAX_PERSONAL` (counted again under the
advisory lock `drive-accounts:<id>`), and an admin whose request reads through a space's
connection without being a member is audited (`access.require`) where a request
chooses its connection, `details.candidates` and `attaching.usable` (review M11a MA-3),
in the request's own committed transaction."""

import asyncio
import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import Principal
from app.modules.audit.models import ADMIN_ACCESS, AuditLog
from app.modules.connectors.models import Purpose
from app.modules.drive.attaching import usable
from app.modules.drive.details import candidates
from app.modules.drive.link_models import DriveLink, TargetKind
from app.modules.drive.models import MAX_PERSONAL, AccountState, DriveAccount
from app.modules.drive.targets import Resolved
from app.modules.integrations.models import IntegrationSetting
from app.modules.oauth.models import OAuthClient
from app.modules.spaces.models import Space, SpaceKind, SpaceRole
from app.modules.spaces.repository import SpaceRepository
from app.modules.users.models import User
from tests.factories import login
from tests.factories_calendar import actor_of
from tests.factories_connectors import secret_key
from tests.factories_drive_accounts import ACCOUNTS, _oauth_stub, oauth_stub, public_url
from tests.factories_integrations import app_of, space_connector
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks
from tests.support.oauth_stub import OAuthStub

__all__ = ["_oauth_stub", "oauth_stub", "public_url", "secret_key"]


async def _people(session: AsyncSession, real_db: RealDb) -> tuple[User, User]:
    owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
    member = await session.scalar(select(User).where(User.email == real_db.member_email))
    assert owner is not None and member is not None
    return owner, member


async def _switched_on(session: AsyncSession, real_db: RealDb) -> None:
    session.add(IntegrationSetting(org_id=real_db.org_id, drive_enabled=True))
    await session.flush()


async def test_two_sessions_cannot_both_make_the_fourth_personal_account(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    oauth_stub: OAuthStub,
    public_url: str,
    secret_key: None,
) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        owner, member = await _people(session, real_db)
        await _switched_on(session, real_db)
        app: OAuthClient = await app_of(session, owner, oauth_stub, Purpose.DRIVE)
        for _ in range(MAX_PERSONAL - 1):
            session.add(DriveAccount(org_id=member.org_id, owner_id=member.id))
    clients = [await make_real_client() for _ in range(2)]
    for client in clients:
        await login(client, real_db.member_email)
    body = {"oauth_client_id": str(app.id)}
    async with real_db.database.session_factory() as holder, holder.begin():
        key = f"drive-accounts:{member.id}"
        await holder.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(key, 0))))
        made = [asyncio.create_task(c.post(ACCOUNTS, json=body)) for c in clients]
        await waiting_for_locks(real_db, 2)
    answers = await asyncio.gather(*made)
    assert sorted(r.status_code for r in answers) == [201, 409]
    refused = next(r for r in answers if r.status_code == 409)
    assert refused.json()["error"]["code"] == "drive.account_limit"
    async with real_db.database.session_factory() as session:
        count = await session.scalar(select(func.count()).where(DriveAccount.owner_id == member.id))
        assert count == MAX_PERSONAL


async def test_an_admin_using_a_space_account_she_is_no_member_of_is_audited(
    real_db: RealDb, oauth_stub: OAuthStub, secret_key: None
) -> None:
    async with real_db.database.session_factory() as session, session.begin():
        owner, member = await _people(session, real_db)
        await _switched_on(session, real_db)
        team = await SpaceRepository(session).add(
            Space(org_id=member.org_id, kind=SpaceKind.TEAM, name="Team")
        )
        await SpaceRepository(session).set_member(
            team.id, Principal.user(member.id), SpaceRole.MODERATOR
        )
        app = await app_of(session, owner, oauth_stub, Purpose.DRIVE)
        connector = await space_connector(session, member, team.id, Purpose.DRIVE, app)
        account = DriveAccount(
            org_id=member.org_id,
            space_id=team.id,
            connector_id=connector.id,
            state=AccountState.ACTIVE,
            google_sub_hash="0" * 16 + "." + "0" * 64,
        )
        session.add(account)
    link = DriveLink(org_id=member.org_id, space_id=team.id, via_space=True, account_id=account.id)
    target = Resolved(TargetKind.TICKET, uuid.uuid4(), team.id)
    for path in ("candidates", "usable"):
        for user, audited in ((member, 0), (owner, 1)):
            async with real_db.database.session_factory() as session, session.begin():
                actor = await actor_of(session, user)
                if path == "candidates":
                    found = await candidates(session, actor, link)
                    assert [a.id for a in found] == [account.id]  # the space's, not her own
                else:
                    held = await session.get(DriveAccount, account.id)
                    assert await usable(session, actor, target, held)  # a moderator's way
            async with real_db.database.session_factory() as session:
                entries = await session.scalars(
                    select(AuditLog).where(
                        AuditLog.action == ADMIN_ACCESS, AuditLog.target_id == team.id
                    )
                )
                assert [e.actor_id for e in entries] == [owner.id] * audited
                await session.execute(delete(AuditLog).where(AuditLog.target_id == team.id))
                await session.commit()
