"""A Drive connection turning `needs_reconnect` (plan M11 decisions 3 and 25): its state
and the one notification `drive_reconnect`, in the caller's transaction.

- `access_refused(session, org_id, account_id, code)`: Google refused the access
  (`NotAuthorized` of a provider call, Tasks 4 onwards; `code` a `google.*` code). The
  row turns `needs_reconnect` with `last_code`; only the turn tells, so a second
  refusal tells no one again. A paused row keeps its pause (it is not used) and notes
  the code, so resuming it reads `needs_reconnect` and tells then (`ending._tell`,
  review R3-3).
- `access_lost(session, accounts)`: the connector of each went with a moved or deleted
  OAuth app (`connectors/moving.py`; the foreign key sets `connector_id` NULL): those
  that were usable turn `needs_reconnect` with `ACCESS_LOST` and are told; a paused one
  notes the code and is told when it is resumed (review R3-3).

Who is told: a person's connection its owner; a space's the people who moderate the
space now (`spaces/moderators.py`). The activity shows it while that holds
(`messaging/activity_drive.py`). Announced live as the system (ids only)."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventActor
from app.core.principal import Principal
from app.modules.drive import notice_repository
from app.modules.drive.models import AccountState, DriveAccount
from app.modules.drive.repository import DriveAccountRepository
from app.modules.messaging.notifications import announce_as
from app.modules.spaces.moderators import space_moderators

ACCESS_LOST = "drive.access_lost"


async def tell(session: AsyncSession, account: DriveAccount) -> int:
    """Tells the account's owner or its space's moderators; how many were told."""
    if account.owner_id is not None:
        people = [account.owner_id]
    else:
        assert account.space_id is not None
        people = await space_moderators(session, account.org_id, account.space_id)
    told = await notice_repository.tell(session, account.org_id, account.id, people)
    system = EventActor(account.org_id, Principal.system())
    for notification in told:
        await announce_as(session, system, account.space_id, notification)
    return len(told)


async def access_refused(
    session: AsyncSession, org_id: uuid.UUID, account_id: uuid.UUID, code: str
) -> bool:
    """See the module's docstring; whether it turned now."""
    account = await DriveAccountRepository(session, org_id).get(account_id, lock=True)
    if account is None:
        return False
    turned = account.shown_state == AccountState.ACTIVE
    if account.last_code == code and not turned:
        return False
    if account.state != AccountState.PAUSED:
        account.state = AccountState.NEEDS_RECONNECT
    account.last_code = code
    account.version += 1
    await session.flush()
    if turned:
        await tell(session, account)
    return turned


async def access_lost(session: AsyncSession, accounts: Sequence[DriveAccount]) -> int:
    """`accounts` locked before their connectors went (`held_for_client`); how many
    turned."""
    turned = 0
    for account in accounts:
        await session.refresh(account)
        was_active = account.state == AccountState.ACTIVE
        if account.state != AccountState.PAUSED:
            account.state = AccountState.NEEDS_RECONNECT
        account.last_code = ACCESS_LOST
        account.version += 1
        await session.flush()
        if was_active:
            await tell(session, account)
            turned += 1
    return turned
