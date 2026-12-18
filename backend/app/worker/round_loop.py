"""Serving a worker loop of rounds that call the network (plan M10 tasks 8b and 13b):
the subscriptions' fetch loop and the linked calendars' sync loop.

`RoundLoop.serve` runs `round()` until the worker stops: at once again while a round
says more may be due, else after `poll_seconds`; a round that raised (its claim
failed: the rows stay due) is logged by `failed_event` with its class only and waits
2, 4, 8 … seconds, at most `MAX_ERROR_WAIT_SECONDS`. A loop with a `wake` event
(the conversion loop, woken by the outbox's NOTIFY) also ends its wait when it is
set. When the worker stops, a round
still waiting on a host is cancelled (nothing it began is written; its rows' leases
run out and another worker takes them), so a hanging host never holds a shutdown.
"""

import asyncio
import logging
from contextlib import suppress

logger = logging.getLogger(__name__)

MAX_ERROR_WAIT_SECONDS = 60.0


class RoundLoop:
    poll_seconds: float = 15.0
    failed_event: str = "worker.round_failed"
    wake: asyncio.Event | None = None

    async def round(self) -> bool:
        """Work what is due; whether more may be due."""
        raise NotImplementedError

    async def serve(self, stop: asyncio.Event) -> None:
        failures = 0
        while not stop.is_set():
            if self.wake is not None:
                self.wake.clear()
            more = False
            try:
                more = await self._until_stopped(stop)
                failures = 0
            except Exception as exc:  # the claim failed: the rows stay due
                failures += 1
                logger.warning(self.failed_event, extra={"error": type(exc).__name__})
            if more:
                continue
            wait = min(2.0**failures, MAX_ERROR_WAIT_SECONDS) if failures else self.poll_seconds
            with suppress(TimeoutError):
                await asyncio.wait_for(self._idle(stop), timeout=wait)

    async def _idle(self, stop: asyncio.Event) -> None:
        """Until the worker stops or, for a loop with one, `wake` is set."""
        if self.wake is None:
            await stop.wait()
            return
        waits = [asyncio.ensure_future(stop.wait()), asyncio.ensure_future(self.wake.wait())]
        try:
            await asyncio.wait(waits, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in waits:
                task.cancel()

    async def _until_stopped(self, stop: asyncio.Event) -> bool:
        """A round, cancelled if the worker stops first (then: False)."""
        work = asyncio.ensure_future(self.round())
        stopping = asyncio.ensure_future(stop.wait())
        try:
            await asyncio.wait({work, stopping}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            stopping.cancel()
            if not work.done():
                work.cancel()
                with suppress(asyncio.CancelledError):
                    await work
        return False if work.cancelled() else work.result()
