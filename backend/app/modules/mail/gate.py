"""How many provider calls run at once in one process (plan M11 decision 13: the gate).

- At most `TOTAL` (8, the wire's threads) calls inside; at most `QUEUE` (4) more wait,
  each at most `WAIT_SECONDS` (10 s) (`core/slot_gate.SlotGate`).
- At most `PER_MAILBOX` (2) calls of one mailbox and `PER_PERSON` (2) of one person,
  waiting ones counted: one person or one slow mailbox never takes the whole gate. These
  are refused at once, never queued.
- Beyond any of them: 429 `mail.busy` with `Retry-After: 5` (`mime_bounded.MailBusy`,
  the same answer as the reader's children).
- A person's share covers what follows her call too (review M11 R12-2): `person`
  holds it across a call and the reading child or a download's cut and scan, and the
  calls inside count only their mailbox. `download` holds one of `OPEN_DOWNLOADS` (2)
  per person from the request until the answer's stream ends (`Share.release`), so
  one person's open downloads keep at most two attachments in `HERD_DATA_DIR/tmp`.
- A caller holds no transaction and no pooled connection while it waits or calls (I5).
- One gate per event loop (a process may run more than one, as the tests do).
"""

import asyncio
from collections import Counter
from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from contextvars import ContextVar
from uuid import UUID
from weakref import WeakKeyDictionary

from app.core.slot_gate import SlotGate
from app.modules.mail import metrics
from app.modules.mail.mime_bounded import MailBusy

TOTAL = 8
QUEUE = 4
WAIT_SECONDS = 10.0
PER_MAILBOX = 2
PER_PERSON = 2
OPEN_DOWNLOADS = 2

Key = tuple[str, UUID]
# The person whose share the current task holds (`Gate.person`).
_SHARED: ContextVar[UUID | None] = ContextVar("mail_gate_shared", default=None)


class Share:
    """One taken share; `release` gives it back (once)."""

    __slots__ = ("_gate", "_key")

    def __init__(self, gate: "Gate", key: Key) -> None:
        self._gate: Gate | None = gate
        self._key = key

    def release(self) -> None:
        if self._gate is not None:
            self._gate._drop([self._key])  # noqa: SLF001
            self._gate = None


class Gate:
    def __init__(
        self,
        total: int = TOTAL,
        queue: int = QUEUE,
        wait: float = WAIT_SECONDS,
        *,
        per_mailbox: int = PER_MAILBOX,
        per_person: int = PER_PERSON,
        open_downloads: int = OPEN_DOWNLOADS,
    ) -> None:
        self._slots = SlotGate(total, queue, wait, busy=MailBusy, waiting=metrics.gate_waiting)
        self._limits = {"mailbox": per_mailbox, "person": per_person, "download": open_downloads}
        self._held: Counter[Key] = Counter()

    def _take(self, keys: list[Key]) -> None:
        if any(self._held[key] >= self._limits[key[0]] for key in keys):
            raise MailBusy()
        for key in keys:
            self._held[key] += 1

    def _drop(self, keys: list[Key]) -> None:
        for key in keys:
            self._held[key] -= 1
            if self._held[key] <= 0:
                del self._held[key]

    def download(self, person_id: UUID) -> Share:
        """One of the person's open downloads, until `Share.release` (429 beyond)."""
        key = ("download", person_id)
        self._take([key])
        return Share(self, key)

    @asynccontextmanager
    async def person(self, person_id: UUID | None) -> AsyncIterator[None]:
        """The person's share held across everything inside (calls, the reading child,
        a download's cut and scan); None (the system) or a share already held takes
        none."""
        if person_id is None or _SHARED.get() == person_id:
            yield
            return
        key = ("person", person_id)
        self._take([key])
        token = _SHARED.set(person_id)
        try:
            yield
        finally:
            _SHARED.reset(token)
            self._drop([key])

    @asynccontextmanager
    async def calling(self, mailbox_id: UUID, person_id: UUID | None) -> AsyncIterator[None]:
        """`person_id` is None for the system (the intake of a team mailbox); inside
        `person` for the same person only the mailbox is counted."""
        keys: list[Key] = [("mailbox", mailbox_id)]
        if person_id is not None and _SHARED.get() != person_id:
            keys.append(("person", person_id))
        self._take(keys)
        try:
            async with self._slots.slot():
                yield
        finally:
            self._drop(keys)


_GATES: "WeakKeyDictionary[asyncio.AbstractEventLoop, Gate]" = WeakKeyDictionary()


def gate() -> Gate:
    loop = asyncio.get_running_loop()
    found = _GATES.get(loop)
    if found is None:
        found = _GATES[loop] = Gate()
    return found


def calling(mailbox_id: UUID, person_id: UUID | None) -> AbstractAsyncContextManager[None]:
    return gate().calling(mailbox_id, person_id)


def person(person_id: UUID | None) -> AbstractAsyncContextManager[None]:
    return gate().person(person_id)
