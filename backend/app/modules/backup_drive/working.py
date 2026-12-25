"""The worker's writes to a `backup_drive` row while it copies or fetches
(`worker/backup_drive.py`): each in a transaction of its own, only while the lease it
took, the connection and its access are still the row's and no maintenance runs; else
`Lost`: nothing is written any more and the work ends where it is."""

import asyncio
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from app.core.clock import Clock
from app.core.db import Database
from app.core.google_api import GoogleAccess
from app.modules.backup_drive import notices
from app.modules.backup_drive.client import CopiesClient
from app.modules.backup_drive.models import Doing
from app.modules.backup_drive.repository import TELL_AT, BackupDriveRepository
from app.modules.backups.live import tell_managers

LEASE = timedelta(minutes=10)  # renewed before every piece (at most 3 minutes)
LOOK_EVERY = timedelta(minutes=5)  # for a new backup
LONGEST_WAIT = timedelta(hours=6)
_ENDED: dict[str, Any] = {"doing": None, "leased_until": None}
_FETCH_OVER: dict[str, Any] = {"fetch_id": None, "fetch_name": None, "fetch_key_ref": None}


class Lost(Exception):
    """Another's work now, or nobody's."""


class Failed(Exception):
    """This copy or fetch failed; `code` says why (never a name or a path)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(slots=True)
class Work:
    """One claimed row as plain values, and its writes."""

    database: Database
    clock: Clock
    paused: Callable[[], bool]
    directory: Path | None
    drive_id: uuid.UUID
    org_id: uuid.UUID
    connector_id: uuid.UUID
    access: GoogleAccess
    lease: datetime
    version: int  # the row's when the access was read
    _writing: asyncio.Lock = field(default_factory=asyncio.Lock)

    @property
    def client(self) -> CopiesClient:
        return CopiesClient(self.access)

    async def write(self, *, tell: bool = False, warn: bool = False, **values: Any) -> None:
        """`tell`: the owners' pages look again; `warn`: they are notified."""
        async with self._writing:  # `held` renews the lease beside the work
            if self.paused():
                raise Lost
            async with self.database.session_factory() as session, session.begin():
                repo = BackupDriveRepository(session)
                if not await repo.mine(self.drive_id, self.connector_id, self.lease, **values):
                    raise Lost
                if warn:
                    await notices.tell(session, self.org_id)
                if tell:
                    await tell_managers(session, self.org_id, None)
            if "leased_until" in values:
                self.lease = values["leased_until"]

    @asynccontextmanager
    async def held(self) -> AsyncIterator[None]:
        """The lease renewed every third of it while something without steps runs."""

        async def renew() -> None:
            with suppress(Lost):  # the next write of the work itself says so
                while True:
                    await asyncio.sleep(LEASE.total_seconds() / 3)
                    await self.write(leased_until=self.clock.now() + LEASE)

        renewing = asyncio.create_task(renew())
        try:
            yield
        finally:
            renewing.cancel()
            await asyncio.gather(renewing, return_exceptions=True)

    async def refused(self, code: str) -> None:
        """Google no longer takes the access this work began with."""
        if self.paused():
            return
        async with self.database.session_factory() as session, session.begin():
            await notices.refused(session, self.org_id, self.connector_id, code, self.version)

    async def begin(self, doing: Doing, total: int) -> None:
        await self.write(tell=True, doing=doing, done_bytes=0, total_bytes=total)

    async def step(self, done: int) -> None:
        """Before the next piece: how far it is, and the lease from now on again."""
        await self.write(done_bytes=done, leased_until=self.clock.now() + LEASE)

    async def rest(self) -> None:
        """Nothing (more) to copy for now."""
        now = self.clock.now()
        await self.write(**_ENDED, next_at=now + LOOK_EVERY, failures=0, last_code=None)

    async def copy_failed(self, failures: int, code: str, wait: timedelta | None = None) -> None:
        """Tried again after 5 minutes, doubling to 6 hours (or when Google said); the
        owners are told the fifth time in a row."""
        failures += 1
        backoff = min(LOOK_EVERY * 2 ** min(failures - 1, 10), LONGEST_WAIT)
        due = self.clock.now() + max(backoff, wait or backoff)
        warn = failures == TELL_AT
        await self.write(
            tell=True, warn=warn, **_ENDED, next_at=due, failures=failures, last_code=code
        )

    async def fetched(self, code: str | None) -> None:
        """The fetch is over (`code`: why it failed); asking again is the owner's."""
        await self.write(tell=True, **_ENDED, **_FETCH_OVER, fetch_code=code)
