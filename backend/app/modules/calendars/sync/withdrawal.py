"""Copies outlive nothing (plan M10 task 16, decision 15, review R16-1/3/5): whatever
takes a copy's event link away keeps its remote object first
(`calendar_remote_deletion`, set-based: one INSERT … SELECT per deletion, never a
statement per event), so a round of its account deletes it at the provider
(`remote_deletions.work_off`).

- `before_deleting`: event rows about to go outright (`removal.delete_outright`, a
  linked calendar emptied, `releasing._empty`; a purged tombstone keeps its copies in
  `EventLinkRepository.purge_tombstones`, whose accounts the deletion's mark woke).
- `withdraw_rows`: event rows that stay but are hidden from everyone (an archived
  calendar's, R16-3): kept, then their copies' event links go.
- `let_go`: a copy target let go or changed (R16-5): its copies; `unlinked`: a link
  about to go (unlinked, or its account disconnected), audited when it was the target;
  `unavailable`: a target that turned `too_large` or `gone` is cleared, audited with
  the state (review M10b-A-5).

Copies linked by their UID (not ours) keep nothing: they are not our objects. The
accounts concerned are woken by one outbox event (`WITHDRAWN`, ids only), whose
handler (`wake`) brings them forward (`SyncRepository.bring_forward`, never before
`not_before`), locking only accounts, in id order: the caller's own locks stay as they
are (a mark or a round never takes another person's account inside its transaction)."""

import uuid
from collections.abc import Sequence

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.clock import SYSTEM_CLOCK, Clock
from app.core.outbox import Acting, Event, emit
from app.modules.audit.recorder import record
from app.modules.calendars.sync import repository
from app.modules.calendars.sync.copy_repository import CopyRepository
from app.modules.calendars.sync.models import CalendarEventLink, CalendarLink
from app.modules.calendars.sync.remote_deletion_repository import RemoteDeletionRepository
from app.modules.calendars.sync.repository import SyncRepository

WITHDRAWN = "calendar_sync.copies_withdrawn"
TARGET_SET = "calendar.copy_target_set"  # audited with the target's link id, or none
CLOCK: Clock = SYSTEM_CLOCK  # tests swap it


async def _woken(session: AsyncSession, actor: Acting, accounts: Sequence[uuid.UUID]) -> None:
    if not accounts:
        return
    await emit(
        session,
        type=WITHDRAWN,
        actor=actor,
        space_id=None,
        subject_type="calendar_account",
        subject_id=accounts[0],
        payload={"account_ids": [str(a) for a in accounts]},
    )


async def before_deleting(session: AsyncSession, actor: Acting, rows: ColumnElement[bool]) -> None:
    """The copies of the event rows `rows` (a condition on `calendar_event`), their
    event links locked (`hold_copies_of`, re-check RC16-2) and kept before the rows go
    outright."""
    repo = RemoteDeletionRepository(session, actor.org_id)
    await repo.hold_copies_of(rows)
    await _woken(session, actor, await repo.keep_copies_of(rows))


async def hold_copies(session: AsyncSession, org_id: uuid.UUID, rows: ColumnElement[bool]) -> None:
    """The copies' event links of the event rows `rows`, locked before a path that may
    delete those rows outright locks any of them (re-check RC16-2)."""
    await RemoteDeletionRepository(session, org_id).hold_copies_of(rows)


async def withdraw_rows(session: AsyncSession, actor: Acting, rows: ColumnElement[bool]) -> None:
    """The copies of rows that stay but no one sees any more: kept, their links gone."""
    repo = RemoteDeletionRepository(session, actor.org_id)
    accounts = await repo.keep_copies_of(rows)
    await repo.drop_copies_of(rows)
    await _woken(session, actor, accounts)


async def let_go(session: AsyncSession, org_id: uuid.UUID, link_id: uuid.UUID) -> None:
    """The copies of a target let go or unlinked (its account, locked by the caller, is
    brought forward by `changing.changed`): ours kept, all their links gone; a remote
    event linked there by its UID is read again as an event (the link's token
    forgotten, review R16-7). Locks the link before its event links."""
    link = await SyncRepository(session, org_id).link(link_id)
    if link is None:
        return
    repo = RemoteDeletionRepository(session, org_id)
    if await repo.holds_linked(link_id):
        link.sync_token = link.sync_page = None
    await repo.keep_copies_in(link_id)
    await repo.drop_copy_links(CalendarEventLink.link_id == link_id)


async def unlinked(session: AsyncSession, actor: Actor, link: CalendarLink) -> None:
    """A link about to go (`releasing.release`): were it its account's copy target, the
    clearing is audited (review R16-16: every clearing is); its copies let go."""
    if await CopyRepository(session, actor.org_id).is_target(link.id):
        details = {"link_id": None}
        await record(session, actor, TARGET_SET, "calendar_account", link.account_id, details)
    await let_go(session, actor.org_id, link.id)


async def unavailable(session: AsyncSession, actor: Actor, link: CalendarLink, state: str) -> None:
    """A link that turned `too_large` or `gone` is sent to no more (review M10b-A-5):
    were it its account's copy target, the target is cleared, audited with the state
    as the reason, and its copies let go (deleted remotely where the provider still
    takes it)."""
    account = await repository.account(session, link.account_id)
    if account is None or account.copy_link_id != link.id:
        return
    account.copy_link_id = None
    details = {"link_id": None, "reason": str(state)}
    await record(session, actor, TARGET_SET, "calendar_account", account.id, details)
    await let_go(session, actor.org_id, link.id)


async def wake(session: AsyncSession, event: Event) -> None:
    """The outbox handler of `WITHDRAWN`: the accounts due now (idempotent)."""
    named = [uuid.UUID(a) for a in event.payload.get("account_ids", [])]
    repo = RemoteDeletionRepository(session, event.org_id)
    sync = SyncRepository(session, event.org_id)
    now = CLOCK.now()
    for account_id in await repo.hold_accounts(named):
        await sync.bring_forward(account_id, now)
