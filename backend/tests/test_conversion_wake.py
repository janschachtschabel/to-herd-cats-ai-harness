"""Waking the conversion loop (plan M5 rest, task 3; review M5 RA3-8): the outbox's
NOTIFY (`Worker._woken`, also on reconnecting) sets the loop's `wake`, and a set `wake`
ends `RoundLoop`'s idle wait before `poll_seconds`, so an upload is converted after at
most one round rather than one poll."""

import asyncio

from app.worker.conversion import ConversionLoop
from app.worker.dispatcher import Dispatcher
from app.worker.main import Worker
from app.worker.registry import HandlerRegistry
from app.worker.round_loop import RoundLoop
from tests.real_db import RealDb


class Counting(RoundLoop):
    poll_seconds = 3600.0  # never by the poll within a test

    def __init__(self) -> None:
        self.wake = asyncio.Event()
        self.rounds = asyncio.Queue[int]()
        self.count = 0

    async def round(self) -> bool:
        self.count += 1
        await self.rounds.put(self.count)
        return False


async def test_a_set_wake_ends_the_idle_wait_before_the_poll() -> None:
    loop, stop = Counting(), asyncio.Event()
    serving = asyncio.ensure_future(loop.serve(stop))
    try:
        assert await asyncio.wait_for(loop.rounds.get(), 5) == 1
        loop.wake.set()
        assert await asyncio.wait_for(loop.rounds.get(), 5) == 2
        loop.wake.set()
        assert await asyncio.wait_for(loop.rounds.get(), 5) == 3
    finally:
        stop.set()
        await asyncio.wait_for(serving, 5)


async def test_without_a_wake_the_loop_waits_for_the_poll() -> None:
    loop, stop = Counting(), asyncio.Event()
    serving = asyncio.ensure_future(loop.serve(stop))
    try:
        assert await asyncio.wait_for(loop.rounds.get(), 5) == 1
        done, _ = await asyncio.wait({asyncio.ensure_future(loop.rounds.get())}, timeout=0.2)
        assert not done  # no second round without a wake or the poll
    finally:
        stop.set()
        await asyncio.wait_for(serving, 5)
    assert loop.count == 1


async def test_the_outbox_notify_wakes_the_conversion_loop(real_db: RealDb) -> None:
    converting = ConversionLoop(real_db.database, paused=lambda: True)
    worker = Worker(
        Dispatcher(real_db.database, HandlerRegistry(), handler_timeout=1),
        converting=converting,
    )
    assert not converting.wake.is_set()
    worker._woken()
    assert converting.wake.is_set()
