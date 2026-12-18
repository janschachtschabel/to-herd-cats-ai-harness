"""A process that started before the migration catches up (review SU-1).

Such a start makes nobody it cannot (`orgs/service.ensure_bootstrap` → `WAITING`) and
serves; `/ready` says not ready until the database is migrated. Once it is, the first
call of a setup route (the sign-in page asks the status on every visit) runs the start's
bootstrap as a start after the migration would: under the same advisory lock, so
replicas and their starts queue, the HERD_BOOTSTRAP_* owner made or the wizard opened,
and while open the code printed once, as a start prints it. Ordinary requests never ask:
only `SetupService.is_open` calls this, and only while the process waits.

A guessable HERD_BOOTSTRAP_ADMIN_PASSWORD would end a start (exit 4); a process already
serving cannot end, so it makes nobody, logs `bootstrap.refused` and stays closed: the
next start ends as ever."""

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.orgs.service import BootstrapRefused, ensure_bootstrap
from app.modules.setup import notice, state
from app.modules.setup.repository import SetupRepository
from app.modules.setup.state import Standing

logger = logging.getLogger(__name__)

_locks: dict[asyncio.AbstractEventLoop, asyncio.Lock] = {}


def _lock() -> asyncio.Lock:
    """One catch-up at a time in this process (each loop its own lock)."""
    loop = asyncio.get_running_loop()
    if loop not in _locks:
        _locks.clear()
        _locks[loop] = asyncio.Lock()
    return _locks[loop]


async def catch_up(session: AsyncSession, settings: Settings) -> None:
    """Judge afresh once the tables exist; nothing while they do not. Commits."""
    async with _lock():
        if not state.waiting():
            return
        setup = SetupRepository(session)
        if not (await setup.present() and await setup.present("app_user")):
            return
        try:
            standing = await ensure_bootstrap(session, settings)
        except BootstrapRefused:
            await session.rollback()
            state.caught_up()
            state.remember_closed()
            return
        await session.commit()
        if standing is Standing.WAITING:
            return  # migrated meanwhile only in part: asked again next time
        state.caught_up()
        logger.info("setup.caught_up", extra={"standing": str(standing)})
        if standing is Standing.OPEN:
            await notice.announce_in(session, settings)
