"""A bounded number of callers at a time in one event loop, with a bounded queue
(lifted from `calendars/import_gate.py`, review M10 task 7b R7b-3 c; also the mail
reader's children, `mail/mime_bounded.py`): `slots` inside, at most `queue` more
waiting, each at most `wait` seconds; beyond either, `busy()` is raised (a 429 with
`Retry-After`). A caller holds no connection while it waits. `waiting`, if given, is told
+1 when a caller begins to wait for a slot and -1 when the wait ends (taken or given up;
mail's gauge `herd_mail_gate_waiting`)."""

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager


class SlotGate:
    def __init__(
        self,
        slots: int,
        queue: int,
        wait: float,
        *,
        busy: Callable[[], Exception],
        waiting: Callable[[int], None] | None = None,
    ) -> None:
        self._slots = asyncio.Semaphore(slots)
        self._capacity = slots + queue
        self._wait = wait
        self._busy = busy
        self._inside = 0
        self._waiting = waiting

    @asynccontextmanager
    async def slot(self) -> AsyncIterator[None]:
        if self._inside >= self._capacity:
            raise self._busy()
        self._inside += 1
        try:
            await self._acquire()
            try:
                yield
            finally:
                self._slots.release()
        finally:
            self._inside -= 1

    async def _acquire(self) -> None:
        if not self._slots.locked():
            await self._slots.acquire()  # free: taken at once, nobody waits
            return
        if self._waiting is not None:
            self._waiting(1)
        try:
            async with asyncio.timeout(self._wait):
                await self._slots.acquire()
        except TimeoutError:
            raise self._busy() from None
        finally:
            if self._waiting is not None:
                self._waiting(-1)
