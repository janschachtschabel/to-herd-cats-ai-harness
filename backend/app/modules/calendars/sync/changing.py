"""A change to an account while a round may run (plan M10 task 13c, review R13c-1).

Every change of an account or its links (linking, a mode, unlinking, a new access,
her pause, the switch, her standing, a moved app) raises the account's `version`, so
a round begun before writes nothing more (`context.Round.write` → `Lost`; a lost
round writes nothing, its lease included). The change therefore also lets the lease
go (`leased_until` NULL) and makes the account due at once (never before its
`not_before`, as `SyncRepository.bring_forward`): the next claim takes it, as the
subscription loop does with a moderator's change. The caller holds the account
locked; the bulk changes of `AccountRepository.pause`/`resume` write the same."""

from datetime import datetime

from app.modules.calendars.sync.models import CalendarAccount


def changed(account: CalendarAccount, now: datetime | None) -> None:
    """The account's version raised and its lease let go; due at `now` unless it is
    sooner or its `not_before` later (`now` None: a state that is not synced)."""
    account.version += 1
    account.leased_until = None
    if now is None:
        return
    at = max(now, account.not_before) if account.not_before is not None else now
    if account.next_sync_at > at:
        account.next_sync_at = at
