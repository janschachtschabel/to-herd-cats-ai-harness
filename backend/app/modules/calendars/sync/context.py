"""What one account's round shares (plan M10 task 13b): the provider and the
person's access, the clock, and `write()`, the one way a round opens a transaction.

`write()` asks right before each transaction whether maintenance began (`paused`)
and whether the lease it was claimed with (`until`) has run out by the clock (review
R13b-2: with one worker nobody takes a lease over, so a round past it must stop by
itself), and, in it, locks the account `FOR SHARE` and checks it is still this
worker's: that lease and the version it had then (a pause or a change by its person
meanwhile raises it). Otherwise `Lost`: the round stops and writes nothing more (its
lease runs out; another worker, or the next round, goes on). The provider is only
ever called between these transactions, never in one, and only through `call`, which
gives each call at most `PROVIDER_CALL_SECONDS` (a timeout is `Unavailable` with the
code `TIMEOUT`, a failure like any other). `asking()` is that guard, shared with the
request paths that ask a provider (review M10b-B-5): an answer that left a provider as
a `ValueError`, `OverflowError` or `RecursionError` (a number too long, JSON nested too
deep) is `Unavailable` `INVALID_ANSWER`, never a 500 or a round's `calendar_sync.error`.

`left`: the events whose sending the round gave up on purpose (a refused precondition,
a row that no longer reads); `pushed`: the links it sent for; `copied`: it sent for the
account's copy target (task 16). `more`: work was left for
the next round, which is then due at once.
"""

import asyncio
import uuid
from collections import Counter
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.clock import Clock
from app.core.db import Database
from app.modules.calendars.sync import repository
from app.modules.calendars.sync.local import person
from app.modules.calendars.sync.provider import Access, SyncProvider, Unavailable
from app.modules.calendars.sync.text_room import TextRoom

PROVIDER_CALL_SECONDS = 60.0
TIMEOUT = "calendar_sync.timeout"
INVALID_ANSWER = "calendar_sync.invalid_answer"
MALFORMED = (ValueError, OverflowError, RecursionError)


@asynccontextmanager
async def asking(seconds: float | None = None) -> AsyncIterator[None]:
    """A provider asked within `seconds` (`PROVIDER_CALL_SECONDS`); its malformed
    answers a failure of ours."""
    try:
        async with asyncio.timeout(PROVIDER_CALL_SECONDS if seconds is None else seconds):
            yield
    except TimeoutError:
        raise Unavailable(TIMEOUT) from None
    except MALFORMED:
        raise Unavailable(INVALID_ANSWER) from None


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
    identity: str | None = field(default=None, repr=False)  # `KnowsIdentity`, this round
    more: bool = False  # work was left for the next round
    left: set[uuid.UUID] = field(default_factory=set)
    pushed: list[tuple[uuid.UUID, uuid.UUID]] = field(default_factory=list)  # (link, calendar)
    copied: bool = False  # it sent for the account's copy target (task 16)
    read_again: set[uuid.UUID] = field(default_factory=set)  # links to read whole (R16-4)
    deletions_waiting: bool = False  # a remote deletion failed for now (RC16-3)
    texts: TextRoom = field(default_factory=TextRoom)  # CalDAV texts kept (RC-M10b-7)

    async def call[T](self, asked: Awaitable[T]) -> T:
        """A provider call within `PROVIDER_CALL_SECONDS` (`asking`)."""
        async with asking():
            return await asked

    @asynccontextmanager
    async def write(self) -> AsyncIterator[AsyncSession]:
        if self.paused():
            raise Lost()
        if self.until is not None and self.clock.now() >= self.until:
            raise Lost()
        async with self.database.session_factory() as session, session.begin():
            if self.until is not None:
                held = await repository.account(session, self.account_id, share=True)
                if held is None or held.leased_until != self.until or held.version != self.version:
                    raise Lost()
            yield session

    async def actor(self, session: AsyncSession) -> Actor:
        return await person(session, self.user_id)
