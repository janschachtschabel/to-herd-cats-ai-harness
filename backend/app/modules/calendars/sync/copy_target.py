"""A person chooses where the mirror copies of her events go (plan M10 task 16,
decision 15): `PUT /api/calendar/accounts/{id}/copy-target` with `link_id` (or null:
no copies) and the account's `version` (409 `calendar_sync.account_version_conflict`).

- The target is a link of the same account (else 422 `calendar_sync.copy_target_invalid`,
  also for an unknown id or one of another person) in `two_way` mode (409
  `calendar_sync.copy_target_not_two_way`: a copy is written there) that is `ok` (409
  `calendar_sync.copy_target_unavailable` with `details.link_state` for one
  `too_large` or `gone`: nothing is sent there; one that turns so is cleared,
  `withdrawal.unavailable`, review M10b-A-5). Choosing one needs
  `calendar.sync`; clearing it works without (as letting go does).
- The copies of the target left behind are withdrawn at once (`withdrawal.withdraw_link`:
  their remote objects kept, their event links gone, review R16-5), so the next round
  deletes them remotely while the link still writes; a remote event linked there by
  its UID is read again as an event of that calendar (its token forgotten, R16-7). The
  target keeps `two_way` (`links.LinkService.set_mode` refuses, 409
  `calendar_sync.copy_target_mode`).
- The change raises the account's version, lets its lease go and makes it due at once
  (`changing.changed`); audited `calendar.copy_target_set` with the link's id.
- Asking for the target it has changes nothing (no version, no audit).

Locks: the account, then the links (the new target, the one left), then the event links
(connector → account → link → event link → calendar)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.clock import Clock
from app.core.errors import Conflict, ValidationFailed
from app.modules.audit.recorder import record
from app.modules.calendars.sync.account_repository import AccountRepository
from app.modules.calendars.sync.accounts import TARGET, AccountService
from app.modules.calendars.sync.changing import changed
from app.modules.calendars.sync.models import CalendarAccount, LinkMode, LinkStatus
from app.modules.calendars.sync.withdrawal import TARGET_SET, let_go


async def set_copy_target(
    session: AsyncSession,
    actor: Actor,
    account_id: uuid.UUID,
    link_id: uuid.UUID | None,
    *,
    version: int,
    clock: Clock,
) -> CalendarAccount:
    account = await AccountService(session, clock).own(actor, account_id, lock=True)
    if account.version != version:
        raise Conflict(
            code="calendar_sync.account_version_conflict",
            details={"current_version": account.version},
        )
    if link_id is not None:
        await require(session, actor, Action.CALENDAR_SYNC)
        link = await AccountRepository(session, actor.org_id).link(link_id, lock=True)
        if link is None or link.account_id != account.id:
            raise ValidationFailed(
                "Not a link of this account", code="calendar_sync.copy_target_invalid"
            )
        if link.mode != LinkMode.TWO_WAY:
            raise Conflict(code="calendar_sync.copy_target_not_two_way")
        if link.state != LinkStatus.OK:  # no longer sent to (review M10b-A-5)
            raise Conflict(
                code="calendar_sync.copy_target_unavailable",
                details={"link_state": str(link.state)},
            )
    if account.copy_link_id == link_id:
        return account
    left = account.copy_link_id
    account.copy_link_id = link_id
    if left is not None:
        await let_go(session, actor.org_id, left)
    changed(account, clock.now())
    await session.flush()
    await record(
        session,
        actor,
        TARGET_SET,
        TARGET,
        account.id,
        {"link_id": str(link_id) if link_id else None},
    )
    return account
