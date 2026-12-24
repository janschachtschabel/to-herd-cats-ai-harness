"""Audit 7, AU7-1: role `all` stops the internal API at the same moment as the collab
child, which on SIGTERM still has to announce itself draining, save what is unsaved and
release its pages through exactly that API (docs/WIKI.md "Draining")."""

import asyncio
import os
import signal
import socket
import sys

from fastapi import FastAPI

from app import launch
from app.launch_collab import CollabProcess

# What collab/server.mjs does when it is stopped, reduced to its requests: one after the
# other through the internal port, each on its own connection, the second and third only
# once the one before is answered (announce draining, save, release).
CHILD = """
import signal, sys, time, urllib.request
base = sys.argv[1]
def ask(step):
    try:
        with urllib.request.urlopen(f"{base}/{step}", timeout=2) as answer:
            return answer.status
    except OSError:
        return 0
def stop(*_):
    for step in ("draining", "save", "release"):
        time.sleep(0.2)
        ask(step)
    sys.exit(0)
signal.signal(signal.SIGTERM, stop)
while ask("ready") != 200:
    time.sleep(0.05)
while True:
    time.sleep(0.05)
"""


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


async def test_the_internal_api_answers_until_the_collab_child_has_saved():
    port = _free_port()
    internal = FastAPI()
    seen: list[str] = []
    ready = asyncio.Event()

    @internal.get("/{step}")
    async def step(step: str) -> dict[str, str]:
        seen.append(step)
        if step == "ready":
            ready.set()
        return {}

    server = launch.HttpServer(launch._config(internal, port, None, 150), last=True)
    child = CollabProcess([sys.executable, "-c", CHILD, f"http://127.0.0.1:{port}"], {})

    async def stop_once_ready() -> None:
        await asyncio.wait_for(ready.wait(), 20)
        await asyncio.sleep(0.2)
        os.kill(os.getpid(), signal.SIGTERM)

    stopping = asyncio.create_task(stop_once_ready())
    async with asyncio.timeout(40):
        await launch.run_servers([server, child])
    await stopping

    assert child.returncode == 0
    assert [s for s in seen if s != "ready"] == ["draining", "save", "release"]
