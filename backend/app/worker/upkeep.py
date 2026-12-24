"""The due loop's expiry upkeep (plan M9 task 8): rows whose time has run out go once
the period of their rule in `app/core/retention.py` has passed (`Upkeep` with `by =
EXPIRY`): ended login sessions after an hour (live editing may still save for them),
OAuth and OIDC flows at their expiry, collab grants an hour after theirs, rate-limit
hits after the longest limiter window (10 minutes), AI rate windows an hour after they
began, calendar events 30 days after they were deleted (tombstones for sync and
feeds), but not one whose deletion a linked calendar has yet to send (`SPARED`:
`sync/event_link_repository.unsent_deletion`, review R13b-11); a mirror copy spares
none, its remote object is kept to delete first (`BEFORE`, task 16, review R16-9). The
modules still clear their own on the way (a login, a new flow, a new grant, a limit
check); the upkeep catches what nobody comes back for.

Before that it records the end of login sessions the idle limit ended
(`HERD_SESSION_IDLE_HOURS`, R18-3), so a longer or no idle limit later does not revive
a session nobody came back to.

It also empties archived calendars of the rows a writer that raced the archive left
in them (`calendars/archived_rows.py`, re-check RC-M10c-C-1), a batch at a time.

It also marks backups whose process died (`backup_run` rows still `running` while no
backup holds the backup lock, plan M9 task 8) `interrupted`, so a backup killed by its
job's time limit does not stay `running`.

`DueLoop.cleanup_if_due` runs it (`run_upkeep`), one transaction per batch and table.
The expiry is judged at the wall time (`wall`), the time the modules write and check
those columns against (a login is valid while `expires_at > utcnow()`), never at the
clock that schedules, which can run ahead of the wall time (the browser tests move it)
and would end logins still valid; the backups at the clock's `now`, which their runs
are written with (`app/ops`)."""

import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from functools import partial

from sqlalchemy import ColumnElement
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import Database
from app.core.retention import EXPIRY, RETENTION, Upkeep
from app.models_registry import Base
from app.modules.auth.repository import SessionRepository
from app.modules.backups.repository import BackupRunRepository
from app.modules.calendars.archived_rows import empty_archived
from app.modules.calendars.sync.event_link_repository import unsent_deletion
from app.modules.calendars.sync.remote_deletion_repository import keep_copies_of_tombstones
from app.worker.upkeep_repository import delete_older

logger = logging.getLogger(__name__)

EXPIRING: dict[str, Upkeep] = {
    table: rule
    for table, rule in RETENTION.items()
    if isinstance(rule, Upkeep) and rule.by == EXPIRY
}


# Rows past their period that stay until something else removes them.
SPARED: dict[str, Callable[[], ColumnElement[bool]]] = {"calendar_event": unsent_deletion}
# What is kept before rows past their period go (given the period's start).
BEFORE: dict[str, Callable[[AsyncSession, datetime], Awaitable[None]]] = {
    "calendar_event": keep_copies_of_tombstones
}


async def remove_expired(session: AsyncSession, table: str, now: datetime, limit: int) -> int:
    """Up to `limit` rows of `table` past their period at `now`; how many."""
    rule = EXPIRING[table]
    target = Base.metadata.tables[table]
    spare = SPARED.get(table)
    before = BEFORE.get(table)
    if before is not None:
        await before(session, now - rule.after)
    return await delete_older(
        session,
        target,
        target.c[rule.since],
        now - rule.after,
        limit,
        spared=spare() if spare else None,
    )


async def end_idle_sessions(session: AsyncSession, wall: datetime, limit: int) -> int:
    """Up to `limit` sessions that went idle by `wall` get that end recorded; how many."""
    hours = get_settings().session_idle_hours
    idle = timedelta(hours=hours) if hours else None
    return await SessionRepository(session, idle).end_idle(wall, limit=limit)


async def run_upkeep(
    database: Database,
    *,
    wall: datetime,
    now: datetime,
    limit: int,
    paused: Callable[[], bool] = lambda: False,
) -> int:
    """The idle sessions' ends, then every expiring table at `wall`, then the rows left
    in archived calendars, then the dead backups at `now`; how many rows were removed.
    Batch by batch (one transaction each), none begun once `paused`. Each table has its
    turn whatever the others did (audit AU3-8): an error is logged by its part's name
    and the first one raised after the last; only a database out of reach ends it at
    once."""
    errors: list[Exception] = []

    async def part(name: str, step: Callable[[AsyncSession], Awaitable[int]]) -> int:
        done = 0
        try:
            while not paused():
                async with database.session_factory() as session, session.begin():
                    count = await step(session)
                done += count
                if count < limit:
                    break
        except (OSError, PoolTimeout):
            raise
        except Exception as exc:
            details = {"part": name, "error": type(exc).__name__}
            logger.warning("due.cleanup_part_failed", extra=details)
            errors.append(exc)
        return done

    async def dead_backups(session: AsyncSession) -> int:
        await BackupRunRepository(session).interrupt_dead(now)
        return 0

    await part("idle_sessions", lambda s: end_idle_sessions(s, wall, limit))
    removed = 0
    for table in EXPIRING:
        removed += await part(table, partial(_expired, table=table, now=wall, limit=limit))
    removed += await part("archived_calendars", lambda s: empty_archived(s, limit))
    await part("dead_backups", dead_backups)
    if errors:
        raise errors[0]
    return removed


async def _expired(session: AsyncSession, *, table: str, now: datetime, limit: int) -> int:
    return await remove_expired(session, table, now, limit)
