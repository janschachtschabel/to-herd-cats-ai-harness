"""Running the launcher's servers together (`app.launch`): uvicorn servers, the worker and
the collab child, stopped by one signal and in order.

A server marked `last` is stopped only once every other one has ended, at the latest
LAST_AFTER_SECONDS after the stop began: the collab child, told to stop, still announces
itself draining, saves what is unsaved and releases its pages through the internal port
(docs/WIKI.md "Draining"; audit AU7-1). The bound outlasts the child's own
(COLLAB_STOP_SECONDS, then SIGKILL) and stays inside the 30 s a container gets."""

import asyncio
import signal
import socket
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from typing import Protocol

import uvicorn

LAST_AFTER_SECONDS = 20.0


class Server(Protocol):
    should_exit: bool

    async def serve(self) -> None: ...


class HttpServer(uvicorn.Server):
    """A uvicorn server that leaves signal handling to `run_servers`.

    Each uvicorn.Server installs its own SIGTERM handler; with two of them the second
    replaces the first, and only one server would ever hear the signal.

    `before_shutdown` runs when the server begins to stop: uvicorn waits for open
    responses to finish, and live streams (`/api/stream`) never do unless told to.
    `last`: stopped after the others.
    """

    def __init__(
        self,
        config: uvicorn.Config,
        before_shutdown: Callable[[], None] | None = None,
        *,
        last: bool = False,
    ) -> None:
        super().__init__(config)
        self.before_shutdown = before_shutdown
        self.last = last

    @contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield

    async def shutdown(self, sockets: list[socket.socket] | None = None) -> None:
        if self.before_shutdown is not None:
            self.before_shutdown()
        await super().shutdown(sockets)


async def _serve(server: Server) -> int:
    """Run one server; its exit code. Uvicorn calls sys.exit(1) when it cannot start, and
    a SystemExit escaping a task would tear down the loop before the other server stops."""
    try:
        await server.serve()
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 1
    return 0


async def run_servers(servers: Sequence[Server]) -> int:
    """Serve until a signal arrives or one server ends; then stop all, those marked
    `last` after the others. The exit code."""
    last = [server for server in servers if getattr(server, "last", False)]
    first = [server for server in servers if server not in last]
    signalled = asyncio.Event()

    def stop() -> None:
        for server in first:
            server.should_exit = True
        signalled.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop)
    tasks = [asyncio.create_task(_serve(server)) for server in (*first, *last)]
    waiting = asyncio.create_task(signalled.wait())
    try:
        await asyncio.wait([*tasks, waiting], return_when=asyncio.FIRST_COMPLETED)
        stop()
        if first:
            await asyncio.wait(tasks[: len(first)], timeout=LAST_AFTER_SECONDS)
        for server in last:
            server.should_exit = True
        return max(await asyncio.gather(*tasks))
    finally:
        waiting.cancel()
        for sig in (signal.SIGTERM, signal.SIGINT):
            loop.remove_signal_handler(sig)
