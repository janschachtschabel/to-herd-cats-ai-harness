"""The gate of provider calls (plan M11 decision 13): 8 at once per process, 2 per
mailbox and 2 per person, 4 waiting at most 10 s, else 429 `mail.busy` with
`Retry-After: 5`. Events stand for calls; nothing waits on the clock but the one
short wait the gate is given."""

import asyncio
from uuid import UUID, uuid4

import pytest

from app.modules.mail import gate
from app.modules.mail.gate import Gate
from app.modules.mail.mime_bounded import MailBusy


async def _inside(
    the_gate: Gate, mailbox: UUID, person: UUID | None, release: asyncio.Event
) -> None:
    async with the_gate.calling(mailbox, person):
        await release.wait()


async def _settle() -> None:
    for _ in range(5):
        await asyncio.sleep(0)


async def test_the_gate_bounds_process_mailbox_and_person() -> None:
    the_gate = Gate()
    release = asyncio.Event()
    anna, mailbox = uuid4(), uuid4()
    calls = [asyncio.create_task(_inside(the_gate, mailbox, anna, release)) for _ in range(2)]
    await _settle()
    with pytest.raises(MailBusy) as busy:  # a third call of the same mailbox
        async with the_gate.calling(mailbox, uuid4()):
            pass
    assert (busy.value.code, busy.value.retry_after, busy.value.status_code) == (
        "mail.busy",
        5,
        429,
    )
    with pytest.raises(MailBusy):  # a third call of the same person, another mailbox
        async with the_gate.calling(uuid4(), anna):
            pass
    # the system (no person) is bound by the mailbox alone
    calls += [asyncio.create_task(_inside(the_gate, uuid4(), None, release)) for _ in range(6)]
    await _settle()
    # eight inside: the next four wait, the thirteenth is refused at once
    waiting = [asyncio.create_task(_inside(the_gate, uuid4(), uuid4(), release)) for _ in range(4)]
    await _settle()
    assert not any(task.done() for task in waiting)
    with pytest.raises(MailBusy):
        async with the_gate.calling(uuid4(), uuid4()):
            pass
    release.set()
    await asyncio.gather(*calls, *waiting)
    async with the_gate.calling(mailbox, anna):  # all let go
        pass


async def test_a_caller_waits_at_most_the_gates_wait() -> None:
    the_gate = Gate(1, 1, 0.05)
    release = asyncio.Event()
    inside = asyncio.create_task(_inside(the_gate, uuid4(), uuid4(), release))
    await _settle()
    with pytest.raises(MailBusy):
        async with the_gate.calling(uuid4(), uuid4()):
            pass
    release.set()
    await inside


async def test_a_refused_call_holds_nothing() -> None:
    the_gate = Gate(per_mailbox=1)
    mailbox = uuid4()
    release = asyncio.Event()
    inside = asyncio.create_task(_inside(the_gate, mailbox, uuid4(), release))
    await _settle()
    for _ in range(5):
        with pytest.raises(MailBusy):
            async with the_gate.calling(mailbox, uuid4()):
                pass
    release.set()
    await inside
    async with the_gate.calling(mailbox, None):
        pass


async def test_one_gate_per_event_loop() -> None:
    assert gate.gate() is gate.gate()
    async with gate.calling(uuid4(), uuid4()):
        pass
