"""Review of M11 task 3 (Drive connections): proofs of the findings in
`.superpowers/sdd/m11/review-task-3.md`. Each test fails until its finding is fixed.

R3-1: a person's reactivation reads the Drive switch without holding it
(`drive/ending.resume_person` → `IntegrationSettingRepository.get`), so it races the
switch's own change: her connections end up paused by a switch that is on (nothing
resumes them), or active under a switch that is off.

R3-2: "Neu verbinden" of a working connection whose `about` call fails (a timeout, a
503, a throttle) revokes the fresh tokens at Google (`oauth/purpose_hooks.drop`). Google
revokes a grant, not one token: every token the same Google account gave the same app
goes with it, the connection's own stored ones included (and, for `other_account`,
those of any other connection on that account). The stub revokes token by token, so the
test only proves the cause: a revocation is sent although the connection keeps tokens
of the same account and app.

R3-3: a connection that loses its access while it rests (the administration switches
Drive off, moves the Drive app's endpoints, switches Drive on again) comes back as
`needs_reconnect`, and nobody is told: `notifications.access_lost` tells only a row
that was active, and `ending.resume_switch` tells no one (decision 25: told when a
connection turns `needs_reconnect`)."""

import asyncio

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.connectors.models import Purpose
from app.modules.drive.models import AccountState, DriveAccount, PauseCode
from app.modules.integrations.models import IntegrationSetting
from app.modules.integrations.service import IntegrationSettingsService
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.oauth.clients import ClientService
from app.modules.oauth.models import OAuthClient
from app.modules.oauth.schemas import ClientUpdate
from app.modules.users.models import User
from app.modules.users.service import UserService
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drive_accounts import (
    ACCOUNTS,
    _drive_stub,
    _oauth_stub,
    connect,
    consent,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
    row,
)
from tests.factories_integrations import switch_on
from tests.real_db import RealDb
from tests.support.google_drive_stub import DriveStub
from tests.support.oauth_stub import OAuthStub

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "oauth_stub",
    "public_url",
]

HASH = "0" * 16 + "." + "0" * 64


async def _people(session: AsyncSession, real_db: RealDb) -> tuple[User, User]:
    owner = await session.scalar(select(User).where(User.email == real_db.owner_email))
    member = await session.scalar(select(User).where(User.email == real_db.member_email))
    assert owner is not None and member is not None
    return owner, member


async def _deactivated_with_account(real_db: RealDb, *, switch_on: bool) -> DriveAccount:
    """The member deactivated, her consented connection paused for it; the switch as
    named, at version 1."""
    async with real_db.database.session_factory() as session, session.begin():
        _, member = await _people(session, real_db)
        session.add(IntegrationSetting(org_id=real_db.org_id, drive_enabled=switch_on))
        member.is_active = False
        account = DriveAccount(
            org_id=member.org_id,
            owner_id=member.id,
            google_sub_hash=HASH,
            state=AccountState.PAUSED,
            pause_code=PauseCode.USER_DEACTIVATED,
        )
        session.add(account)
    return account


async def _done_or_waiting(real_db: RealDb, task: "asyncio.Task[None]") -> None:
    """Until the task ended or a backend of the test database waits for a lock."""
    async with real_db.database.session_factory() as session:
        for _ in range(500):
            if task.done():
                return
            waiting = await session.scalar(
                text(
                    "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()"
                    " AND wait_event_type = 'Lock'"
                )
            )
            if waiting:
                return
            await session.rollback()  # the statistics are a snapshot per transaction
            await asyncio.sleep(0.02)
    raise AssertionError("the reactivation neither ended nor waited")


async def _race(real_db: RealDb, *, switch_to: bool) -> tuple[DriveAccount, bool]:
    """The switch is being turned (its transaction open, its pauses or resumptions
    done) while the member is reactivated and that commits; then the switch commits."""
    account = await _deactivated_with_account(real_db, switch_on=not switch_to)
    factory = real_db.database.session_factory
    async with factory() as turning, factory() as reactivating:
        owner, member = await _people(turning, real_db)
        await IntegrationSettingsService(turning).set(
            await actor_of(turning, owner), {"drive_enabled": switch_to}, 1
        )

        async def reactivate() -> None:
            owner_again, _ = await _people(reactivating, real_db)
            await UserService(reactivating).reactivate(
                await actor_of(reactivating, owner_again), member.id
            )
            await reactivating.commit()

        # Today the reactivation does not wait and commits first; one that holds the
        # switch waits for the turning transaction, which then commits first.
        racing = asyncio.create_task(reactivate())
        await _done_or_waiting(real_db, racing)
        await turning.commit()
        await racing
    async with factory() as session:
        stored = await session.get(DriveAccount, account.id)
        setting = await session.scalar(select(IntegrationSetting))
        assert stored is not None and setting is not None
        return stored, setting.drive_enabled


async def test_a_reactivation_racing_the_switch_on_leaves_nothing_paused_by_the_switch(
    real_db: RealDb,
) -> None:
    stored, enabled = await _race(real_db, switch_to=True)
    assert enabled is True
    # The switch is on and she is active: nothing may rest "by the switch" (only the
    # switch turning on resumes such a pause, and it already did).
    assert (stored.state, stored.pause_code) == (AccountState.ACTIVE, None)


async def test_a_reactivation_racing_the_switch_off_leaves_nothing_active(
    real_db: RealDb,
) -> None:
    stored, enabled = await _race(real_db, switch_to=False)
    assert enabled is False
    assert (stored.state, stored.pause_code) == (AccountState.PAUSED, PauseCode.SWITCH_OFF)


async def test_a_failed_reconnect_of_a_working_connection_revokes_nothing_at_google(
    people: People,
    drive_app: OAuthClient,
    oauth_stub: OAuthStub,
    drive_google: DriveStub,
    session: AsyncSession,
) -> None:
    await switch_on(people.admin, mail=False)
    hers = await connect(people.alice, oauth_stub, drive_app)
    assert hers.status == "connected"
    stored = await row(session, hers.account["id"])
    assert stored is not None and stored.shown_state == "active"
    r = await people.alice.post(
        f"{ACCOUNTS}/{hers.account['id']}/reconnect", json={"version": stored.version}
    )
    assert r.status_code == 200, r.text
    drive_google.state.fail(503)  # Drive's `about` is down for a moment
    assert await consent(people.alice, oauth_stub, r.json()["authorization_url"]) == "failed"
    stored = await row(session, hers.account["id"])
    assert stored is not None and stored.shown_state == "active"  # it reads as working
    # The same Google account, the same app: revoking the fresh token at Google takes
    # the grant, and with it the tokens this connection still holds.
    assert oauth_stub.state.revoked == []


async def test_a_connection_that_lost_its_access_while_paused_tells_its_owner_when_resumed(
    people: People, drive_app: OAuthClient, oauth_stub: OAuthStub, session: AsyncSession
) -> None:
    await switch_on(people.admin, mail=False)
    hers = await connect(people.alice, oauth_stub, drive_app)
    await switch_on(people.admin, drive=False, mail=None)  # Drive rests ...
    admin = await actor_of(session, people.users["admin"])
    await ClientService(session, Purpose.DRIVE).update(  # ... the app is moved ...
        admin,
        drive_app.id,
        ClientUpdate(version=drive_app.version, token_endpoint=f"{oauth_stub.url}/token2"),
    )
    await switch_on(people.admin, drive=True, mail=None)  # ... and Drive is on again
    stored = await row(session, hers.account["id"])
    assert stored is not None
    assert (stored.shown_state, stored.last_code) == ("needs_reconnect", "drive.access_lost")
    told = await session.scalars(
        select(Notification.user_id).where(
            Notification.drive_account_id == stored.id,
            Notification.reason == NotificationReason.DRIVE_RECONNECT,
        )
    )
    assert list(told) == [people.users["alice"].id]
