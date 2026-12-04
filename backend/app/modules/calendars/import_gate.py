"""How many imports work at once in one process (review M10 task 7b, R7b-3 c).

- Parsing (`ical_bounded.parse_bounded`): `PARSE_SLOTS` children at once, at most
  `PARSE_QUEUE` more callers wait (each holds its file, up to 5 MiB), each at most
  `WAIT_SECONDS`.
- Writing (`importing.import_ics`, one transaction of up to 5,000 events): one at a
  time, at most `WRITE_QUEUE` more wait, each at most `WAIT_SECONDS`. Its checks run
  in a worker thread event by event (`importing`), so the event loop serves other
  requests meanwhile; one write phase at a time keeps that thread and the pool's
  connections to one import's share.
- A caller beyond the queue, or one that waited `WAIT_SECONDS`, is refused with 429
  `calendar.import_busy` and `Retry-After`; it holds no connection while it waits
  (the route committed before) and nothing is written.
- One gate per event loop (a process may run more than one, as the tests do).
"""

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from weakref import WeakKeyDictionary

from app.core.errors import RateLimited

PARSE_SLOTS = 2
PARSE_QUEUE = 4
WRITE_QUEUE = 4
WAIT_SECONDS = 10.0


class ImportBusy(RateLimited):
    """Every import slot is taken and the queue is full, or the wait was too long."""

    code = "calendar.import_busy"
    retry_after = 5

    def __init__(self) -> None:
        super().__init__("Other imports are running; try again in a moment")


class Gate:
    """`slots` at a time; at most `queue` more wait, each at most `wait` seconds."""

    def __init__(self, slots: int, queue: int, wait: float) -> None:
        self._slots = asyncio.Semaphore(slots)
        self._capacity = slots + queue
        self._wait = wait
        self._inside = 0

    @asynccontextmanager
    async def slot(self) -> AsyncIterator[None]:
        if self._inside >= self._capacity:
            raise ImportBusy()
        self._inside += 1
        try:
            try:
                async with asyncio.timeout(self._wait):
                    await self._slots.acquire()
            except TimeoutError:
                raise ImportBusy() from None
            try:
                yield
            finally:
                self._slots.release()
        finally:
            self._inside -= 1


_PARSING: "WeakKeyDictionary[asyncio.AbstractEventLoop, Gate]" = WeakKeyDictionary()
_WRITING: "WeakKeyDictionary[asyncio.AbstractEventLoop, Gate]" = WeakKeyDictionary()


def _gate(
    gates: "WeakKeyDictionary[asyncio.AbstractEventLoop, Gate]", slots: int, queue: int
) -> Gate:
    loop = asyncio.get_running_loop()
    gate = gates.get(loop)
    if gate is None:
        gate = gates[loop] = Gate(slots, queue, WAIT_SECONDS)
    return gate


def parsing() -> Gate:
    return _gate(_PARSING, PARSE_SLOTS, PARSE_QUEUE)


def writing() -> Gate:
    return _gate(_WRITING, 1, WRITE_QUEUE)
