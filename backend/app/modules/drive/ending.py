"""Drive connections that end or rest without their owner disconnecting them (plan M11
decisions 3 and 5), in the caller's transaction, audited with ids, counts and a reason:

- `release(session, actor, accounts, reason)`: the one way a connection goes (also
  "Trennen", `accounts.py`): its tokens revoked at Google after the commit
  (`oauth/revocation.py`), then the row and its connector deleted. The rows come
  locked; their connectors are locked after them (M11's lock order). Links that named
  it keep their titles (task 4: `drive_link.account_id` set NULL).
- `end_person` / `end_space`: a person or space about to be deleted: hers or its
  connection is revoked first, as the cascade alone revokes nothing. No path deletes a
  space today; rejecting a never-active signup (`users/service.reject_signup`) ends the
  person's.
- `pause(..., code)` / `resume_switch` / `resume_person`: the switch off pauses every
  connection not paused (`switch_off`); a person's deactivation pauses hers
  (`user_deactivated`, also over the switch's pause); the switch on again resumes only
  what it paused (a connection of an inactive person stays), her reactivation hers
  (paused by the switch instead while it is off). `drive.paused`/`drive.resumed`."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.connectors.models import Connector, Purpose
from app.modules.connectors.repository import delete_connectors, personal_of, space_of
from app.modules.drive.models import DriveAccount, PauseCode
from app.modules.drive.repository import DriveAccountRepository
from app.modules.integrations.repository import IntegrationSettingRepository
from app.modules.oauth.repository import ClientRepository
from app.modules.oauth.revocation import schedule_revocation

DISCONNECTED = "drive.disconnected"
PAUSED = "drive.paused"
RESUMED = "drive.resumed"


async def release(
    session: AsyncSession, actor: Actor, accounts: Sequence[DriveAccount], reason: str
) -> None:
    """See the module's docstring; `reason` goes into each audit entry."""
    clients = ClientRepository(session, actor.org_id, Purpose.DRIVE)
    rows = DriveAccountRepository(session, actor.org_id)
    connectors: list[Connector] = []
    for account in accounts:
        if account.owner_id is not None:
            repo = personal_of(session, actor.org_id, account.owner_id, Purpose.DRIVE)
        else:
            assert account.space_id is not None
            repo = space_of(session, actor.org_id, account.space_id, Purpose.DRIVE)
        connector = None
        if account.connector_id is not None:
            connector = await repo.get(account.connector_id, lock=True)
        if connector is not None and connector.oauth_client_id is not None:
            client = await clients.get(connector.oauth_client_id)
            if client is not None:
                schedule_revocation(session, connector, client)
            connectors.append(connector)
        details: dict[str, object] = {"reason": reason, "ownership": account.ownership.value}
        if account.space_id is not None:
            details["space_id"] = str(account.space_id)
        await record(session, actor, DISCONNECTED, "drive_account", account.id, details)
        await rows.delete(account)
    await delete_connectors(session, connectors)


async def end_person(session: AsyncSession, actor: Actor, user_id: uuid.UUID) -> None:
    accounts = await DriveAccountRepository(session, actor.org_id).of_owner(user_id)
    await release(session, actor, accounts, "user_deleted")


async def end_space(session: AsyncSession, actor: Actor, space_id: uuid.UUID) -> None:
    accounts = await DriveAccountRepository(session, actor.org_id).of_spaces([space_id])
    await release(session, actor, accounts, "space_deleted")


async def pause(
    session: AsyncSession, actor: Actor, code: PauseCode, *, owner_id: uuid.UUID | None = None
) -> None:
    paused = await DriveAccountRepository(session, actor.org_id).pause(code, owner_id=owner_id)
    await _audit(session, actor, PAUSED, code, paused, owner_id)


async def resume_switch(session: AsyncSession, actor: Actor) -> None:
    repo = DriveAccountRepository(session, actor.org_id)
    resumed = await repo.resume(PauseCode.SWITCH_OFF, still=None)
    await _audit(session, actor, RESUMED, PauseCode.SWITCH_OFF, resumed, None)


async def resume_person(session: AsyncSession, actor: Actor, user_id: uuid.UUID) -> None:
    setting = await IntegrationSettingRepository(session, actor.org_id).get()
    switch_on = setting is not None and setting.drive_enabled
    repo = DriveAccountRepository(session, actor.org_id)
    still = None if switch_on else PauseCode.SWITCH_OFF
    moved = await repo.resume(PauseCode.USER_DEACTIVATED, owner_id=user_id, still=still)
    if switch_on:
        await _audit(session, actor, RESUMED, PauseCode.USER_DEACTIVATED, moved, user_id)


async def _audit(
    session: AsyncSession,
    actor: Actor,
    action: str,
    code: PauseCode,
    ids: list[uuid.UUID],
    owner_id: uuid.UUID | None,
) -> None:
    if not ids:
        return
    details = {"reason": code.value, "count": len(ids), "ids": sorted(str(i) for i in ids)}
    if owner_id is not None:
        await record(session, actor, action, "user", owner_id, details)
    else:
        await record(session, actor, action, "organization", actor.org_id, details)
