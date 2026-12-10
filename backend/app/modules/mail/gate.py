"""How many provider calls run at once in one process (plan M11 decision 13: the gate).

- At most `TOTAL` (8, the wire's threads) calls inside; at most `QUEUE` (4) more wait,
  each at most `WAIT_SECONDS` (10 s) (`core/slot_gate.SlotGate`).
- At most `PER_MAILBOX` (2) calls of one mailbox and `PER_PERSON` (2) of one person,
  waiting ones counted: one person or one slow mailbox never takes the whole gate. These
  are refused at once, never queued.
- Beyond any of them: 429 `mail.busy` with `Retry-After: 5` (`mime_bounded.MailBusy`,
  the same answer as the reader's children).
- A caller holds no transaction and no pooled connection while it waits or calls (I5).
- One gate per event loop (a process may run more than one, as the tests do).
"""

import asyncio
from collections import Counter
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from uuid import UUID
from weakref import WeakKeyDictionary

from app.core.slot_gate import SlotGate
from app.modules.mail.mime_bounded import MailBusy

TOTAL = 8
QUEUE = 4
WAIT_SECONDS = 10.0
PER_MAILBOX = 2
PER_PERSON = 2


class Gate:
    def __init__(
        self,
        total: int = TOTAL,
        queue: int = QUEUE,
        wait: float = WAIT_SECONDS,
        *,
        per_mailbox: int = PER_MAILBOX,
        per_person: int = PER_PERSON,
    ) -> None:
        self._slots = SlotGate(total, queue, wait, busy=MailBusy)
        self._limits = {"mailbox": per_mailbox, "person": per_person}
        self._held: Counter[tuple[str, UUID]] = Counter()

    @asynccontextmanager
    async def calling(self, mailbox_id: UUID, person_id: UUID | None) -> AsyncIterator[None]:
        """`person_id` is None for the system (the intake of a team mailbox)."""
        keys = [("mailbox", mailbox_id)]
        if person_id is not None:
            keys.append(("person", person_id))
        if any(self._held[key] >= self._limits[key[0]] for key in keys):
            raise MailBusy()
        for key in keys:
            self._held[key] += 1
        try:
            async with self._slots.slot():
                yield
        finally:
            for key in keys:
                self._held[key] -= 1
                if self._held[key] <= 0:
                    del self._held[key]


_GATES: "WeakKeyDictionary[asyncio.AbstractEventLoop, Gate]" = WeakKeyDictionary()


def gate() -> Gate:
    loop = asyncio.get_running_loop()
    found = _GATES.get(loop)
    if found is None:
        found = _GATES[loop] = Gate()
    return found


def calling(mailbox_id: UUID, person_id: UUID | None) -> AbstractAsyncContextManager[None]:
    return gate().calling(mailbox_id, person_id)
