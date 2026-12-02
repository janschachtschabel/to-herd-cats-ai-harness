"""What one account's round shares (plan M10 task 13b): the provider and the
person's access, the clock, and `write()`, the one way a round opens a transaction.

`write()` asks right before each transaction whether maintenance began (`paused`)
and, in it, locks the account `FOR SHARE` and checks it is still this worker's: the
lease it was claimed with (`until`) and the version it had then (a pause or a change
by its person meanwhile raises it). Otherwise `Lost`: the round stops and writes
nothing more (its lease runs out; another worker, or the next round, goes on). The
provider is only ever called between these transactions, never in one.
"""

import uuid
from collections import Counter
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.clock import Clock
from app.core.db import Database
from app.modules.calendars.sync import repository
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.provider import Access, SyncProvider


class Lost(Exception):  # noqa: N818 (a state: the round is no longer ours)
    pass


@dataclass
class Round:
    database: Database
    provider: SyncProvider
    access: Access
    clock: Clock
    org_id: uuid.UUID
    user_id: uuid.UUID
    account_id: uuid.UUID
    until: datetime | None
    version: int | None
    paused: Callable[[], bool]
    counts: Counter[str] = field(default_factory=Counter)
    more: bool = False  # work was left for the next round

    @asynccontextmanager
    async def write(self) -> AsyncIterator[AsyncSession]:
        if self.paused():
            raise Lost()
        async with self.database.session_factory() as session, session.begin():
            if self.until is not None:
                held = await repository.account(session, self.account_id, share=True)
                if held is None or held.leased_until != self.until or held.version != self.version:
                    raise Lost()
            yield session

    async def actor(self, session: AsyncSession) -> Actor:
        return await person(session, self.user_id)
