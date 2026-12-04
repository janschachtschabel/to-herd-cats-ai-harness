"""A person pauses her own account and resumes it (plan M10 task 13c, rulings on the
review: the plan's goal names „anhalten“), `PUT /api/calendar/accounts/{id}` with
`paused` and the account's `version` (409 `calendar_sync.account_version_conflict`).

- Pausing works without `calendar.sync` (as letting go does): a syncing account
  (`active`, `failing`) or one the switch or her standing paused turns `paused` with
  `last_code` `PAUSED_BY_PERSON`; the switch and her standing never resume it
  (`AccountRepository.resume`), also when they go off and on again. A refused account
  (`needs_reconnect`) is not paused (409 `calendar_sync.not_syncing`): it waits for
  her access anyway.
- Resuming needs `calendar.sync` (403 `auth.permission_denied`, so never while the
  switch is off or she cannot sync): `active`, or `failing` again after five failures
  (its count kept, the code of its last failure not), due at once.
- Asking for the state the account is in changes nothing (no version, no audit).
Each change raises the version and lets the lease go (`changing.changed`); audited
`calendar.account_paused`, `calendar.account_resumed`, ids only."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.clock import Clock
from app.core.errors import Conflict
from app.modules.audit.recorder import record
from app.modules.calendars.sync.account_repository import PAUSED_BY_PERSON, SYNCING
from app.modules.calendars.sync.accounts import TARGET, AccountService
from app.modules.calendars.sync.changing import changed
from app.modules.calendars.sync.models import MAX_FAILURES, AccountState, CalendarAccount


def paused_by_her(account: CalendarAccount) -> bool:
    return account.state == AccountState.PAUSED and account.last_code == PAUSED_BY_PERSON


async def set_paused(
    session: AsyncSession,
    actor: Actor,
    account_id: uuid.UUID,
    *,
    paused: bool,
    version: int,
    clock: Clock,
) -> CalendarAccount:
    account = await AccountService(session, clock).own(actor, account_id, lock=True)
    if account.version != version:
        raise Conflict(
            code="calendar_sync.account_version_conflict",
            details={"current_version": account.version},
        )
    if paused == paused_by_her(account):
        return account
    if paused:
        if account.state not in (*SYNCING, AccountState.PAUSED):
            raise Conflict(code="calendar_sync.not_syncing")
        account.state, account.last_code = AccountState.PAUSED, PAUSED_BY_PERSON
        changed(account, None)
        action = "calendar.account_paused"
    else:
        await require(session, actor, Action.CALENDAR_SYNC)
        failing = account.failures >= MAX_FAILURES
        account.state = AccountState.FAILING if failing else AccountState.ACTIVE
        account.last_code = None
        changed(account, clock.now())
        action = "calendar.account_resumed"
    await session.flush()
    await record(session, actor, action, TARGET, account.id)
    return account
