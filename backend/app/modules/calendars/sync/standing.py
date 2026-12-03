"""Who is synced (plan M10 decision 13, I15, task 13c): only accounts of active people
who are no guests, while the organisation's switch is on (`CalendarAccount.due` asks
the same). What changes that changes the accounts' state too, in the caller's
transaction, so the state says why an account rests:

- `pause_all`: the switch went off (`calendars/settings.py`): every syncing account
  (`active`, `failing`) is `paused`; nothing is deleted. `resume_all`: it went on
  again: every paused account of a person who may sync resumes, due at once.
- `pause_of`: the person was deactivated or made a guest (`users/service.py`);
  `resume_of`: she was reactivated or is no guest any more, while the switch is on.
- `access_lost`: the access of a connector was dropped because its app moved
  (`connectors/moving.py`: the secret goes only where it was given for): its accounts
  are `needs_reconnect` (`calendar_sync.origin_moved`) and their people are told.
  `access_restored`: the connector holds an access again (a new app password, or the
  end of an OAuth flow, `oauth/flow.py`): its refused accounts are synced again at
  once (`paused` while their person may not sync).

Each raises the account's `version` and lets its lease go (`changing.py`, review
R13c-1), so a round begun before writes nothing more (`sync/context.Round.write`) and
the next claim takes the account at once. An account its person paused herself
(`AccountService.set_paused`, `PAUSED_BY_PERSON`) keeps her pause: the switch and her
standing resume only the accounts they paused. Pausing and resuming are audited once
with the count (`calendar.sync_paused`, `calendar.sync_resumed`), ids only.

Locks: a connector before its accounts (`access_lost`, `access_restored`), as every
path takes connector → account → link → event link → calendar (review R13c-2)."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.audit.recorder import record
from app.modules.calendars.sync.account_repository import AccountRepository
from app.modules.calendars.sync.changing import changed
from app.modules.calendars.sync.models import AccountState
from app.modules.calendars.sync.telling import tell

ORIGIN_MOVED = "calendar_sync.origin_moved"


async def _audit(
    session: AsyncSession, actor: Actor, action: str, user_id: uuid.UUID | None, count: int
) -> None:
    if not count:
        return
    target_type, target_id = ("user", user_id) if user_id else ("organization", actor.org_id)
    await record(session, actor, action, target_type, target_id, {"count": count})


async def pause_all(session: AsyncSession, actor: Actor) -> int:
    count = await AccountRepository(session, actor.org_id).pause()
    await _audit(session, actor, "calendar.sync_paused", None, count)
    return count


async def resume_all(session: AsyncSession, actor: Actor, now: datetime) -> int:
    count = await AccountRepository(session, actor.org_id).resume(now)
    await _audit(session, actor, "calendar.sync_resumed", None, count)
    return count


async def pause_of(session: AsyncSession, actor: Actor, user_id: uuid.UUID) -> int:
    count = await AccountRepository(session, actor.org_id).pause(user_id)
    await _audit(session, actor, "calendar.sync_paused", user_id, count)
    return count


async def resume_of(session: AsyncSession, actor: Actor, user_id: uuid.UUID, now: datetime) -> int:
    repo = AccountRepository(session, actor.org_id)
    if not await repo.may_sync(user_id):
        return 0
    count = await repo.resume(now, user_id)
    await _audit(session, actor, "calendar.sync_resumed", user_id, count)
    return count


async def access_lost(session: AsyncSession, org_id: uuid.UUID, connector_id: uuid.UUID) -> None:
    for account in await AccountRepository(session, org_id).of_connector(connector_id):
        account.state, account.last_code = AccountState.NEEDS_RECONNECT, ORIGIN_MOVED
        changed(account, None)
        await session.flush()
        await tell(session, org_id, account.user_id, account.id)


async def access_restored(
    session: AsyncSession, org_id: uuid.UUID, connector_id: uuid.UUID, now: datetime
) -> None:
    repo = AccountRepository(session, org_id)
    for account in await repo.of_connector(connector_id):
        if account.state != AccountState.NEEDS_RECONNECT:
            continue
        syncing = await repo.may_sync(account.user_id)
        account.state = AccountState.ACTIVE if syncing else AccountState.PAUSED
        account.failures, account.last_code, account.not_before = 0, None, None
        changed(account, now)
    await session.flush()
