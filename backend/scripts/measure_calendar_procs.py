"""Processes of the calendar's measurement (plan M10 Task 23): worker processes as
production runs them (`python -m app.launch`, `HERD_ROLE=worker`, each on an internal
port of its own), their resident memory (`/proc/<pid>/status`) and the database
connections they hold (`pg_stat_activity` of the measured database, from a connection
of the sampler's own, which is left out), sampled every `EVERY` seconds; their counters
read from `/metrics`.

Every process is the measurement's own: started here, stopped here (SIGTERM, then
SIGKILL after `STOP_SECONDS`), never another one. The database is the measurement's own
too (`HERD_MEASURE_DATABASE_URL`), so every other connection to it is a worker's or
the measuring process's own.
"""

import asyncio
import os
import re
import signal
import subprocess
import sys
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

EVERY = 0.25
READY_SECONDS = 60.0
STOP_SECONDS = 20.0
BACKEND = Path(__file__).resolve().parents[1]
SECRET_KEY = "measure-calendar-secret-key-".ljust(48, "k")  # never a real one


def _status_kib(pid: int, field_name: str) -> int:
    try:
        status = Path(f"/proc/{pid}/status").read_text()
    except OSError:
        return 0
    found = re.search(rf"^{field_name}:\s+(\d+) kB", status, re.MULTILINE)
    return int(found.group(1)) if found else 0


def rss_kib(pid: int) -> int:
    """The process's resident set now (KiB); 0 once it is gone."""
    return _status_kib(pid, "VmRSS")


def _cmdline(pid: int) -> bytes:
    try:
        return Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return b""


def _children(pid: int) -> list[int]:
    found: list[int] = []
    for task in Path(f"/proc/{pid}/task").glob("*"):
        with suppress(OSError):
            found += [int(c) for c in (task / "children").read_text().split()]
    return found


def children_peak_kib(pid: int) -> int:
    """The largest own peak (`VmHWM`, KiB) among the process's children now; 0 without
    one. A child still running the parent's program (between fork and exec its peak is
    the parent's) is left out. Not `RUSAGE_CHILDREN`: on Linux a child's `ru_maxrss`
    starts at the parent's resident set (review R23-1)."""
    parent = _cmdline(pid)
    own = [c for c in _children(pid) if _cmdline(c) not in (b"", parent)]
    return max((_status_kib(c, "VmHWM") for c in own), default=0)


@dataclass
class Worker:
    process: subprocess.Popen[bytes]
    port: int
    log: Path

    @property
    def pid(self) -> int:
        return self.process.pid


def worker_env(database_url: str, port: int, extra: dict[str, str]) -> dict[str, str]:
    """The environment of a worker: this one without any HERD_ setting, then the
    measurement's (no proxy for the loopback stub)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("HERD_")}
    env.update(
        {
            "HERD_ROLE": "worker",
            "HERD_DATABASE_URL": database_url,
            "HERD_INTERNAL_PORT": str(port),
            "HERD_PUBLIC_PORT": str(port + 1000),
            "HERD_SECRET_KEY": SECRET_KEY,
            "HERD_LOG_FORMAT": "text",
            "HERD_LOG_LEVEL": "WARNING",
            "NO_PROXY": "localhost,127.0.0.1",
            "no_proxy": "localhost,127.0.0.1",
            **extra,
        }
    )
    return env


def start_worker(database_url: str, port: int, logs: Path, extra: dict[str, str]) -> Worker:
    log = logs / f"worker-{port}.log"
    with log.open("wb") as sink:
        process = subprocess.Popen(  # noqa: S603 - this interpreter, fixed arguments
            [sys.executable, "-m", "app.launch"],
            cwd=BACKEND,
            env=worker_env(database_url, port, extra),
            stdout=sink,
            stderr=subprocess.STDOUT,
        )
    return Worker(process, port, log)


async def ready(worker: Worker) -> None:
    """Wait until the worker's `/ready` answers 200 (its loop runs)."""
    deadline = asyncio.get_running_loop().time() + READY_SECONDS
    async with httpx.AsyncClient(trust_env=False) as client:
        while asyncio.get_running_loop().time() < deadline:
            if worker.process.poll() is not None:
                raise SystemExit(f"worker on {worker.port} ended: see {worker.log}")
            with suppress(httpx.HTTPError):
                r = await client.get(f"http://127.0.0.1:{worker.port}/ready", timeout=2)
                if r.status_code == 200:
                    return
            await asyncio.sleep(0.2)
    raise SystemExit(f"worker on {worker.port} not ready: see {worker.log}")


async def counter(worker: Worker, name: str, labels: str) -> float:
    """A counter's value from the worker's `/metrics` (`name{labels}`); 0 if absent."""
    async with httpx.AsyncClient(trust_env=False) as client:
        r = await client.get(f"http://127.0.0.1:{worker.port}/metrics", timeout=5)
    for line in r.text.splitlines():
        if line.startswith(f"{name}{{") and labels in line:
            return float(line.rsplit(" ", 1)[1])
    return 0.0


def stop(worker: Worker) -> None:
    if worker.process.poll() is not None:
        return
    worker.process.send_signal(signal.SIGTERM)
    try:
        worker.process.wait(timeout=STOP_SECONDS)
    except subprocess.TimeoutExpired:
        worker.process.kill()
        worker.process.wait()


@dataclass
class Sampler:
    """Resident memory of the workers, the largest own peak of their children (the
    parses; a child shorter than `EVERY` may be missed) and the database's connections,
    every `EVERY` seconds while it runs."""

    database_url: str
    pids: list[int]
    rss: dict[int, list[int]] = field(default_factory=dict)
    children: dict[int, list[int]] = field(default_factory=dict)
    connections: list[int] = field(default_factory=list)
    _task: asyncio.Task[None] | None = None
    _stop: asyncio.Event = field(default_factory=asyncio.Event)

    async def _run(self) -> None:
        engine = create_async_engine(self.database_url, pool_size=1, max_overflow=0)
        query = text(
            "SELECT count(*) FROM pg_stat_activity"
            " WHERE datname = current_database() AND pid <> pg_backend_pid()"
        )
        try:
            async with engine.connect() as connection:
                while not self._stop.is_set():
                    for pid in self.pids:
                        self.rss.setdefault(pid, []).append(rss_kib(pid))
                        self.children.setdefault(pid, []).append(children_peak_kib(pid))
                    self.connections.append(int(await connection.scalar(query) or 0))
                    await connection.commit()
                    with suppress(TimeoutError):
                        await asyncio.wait_for(self._stop.wait(), timeout=EVERY)
        finally:
            await engine.dispose()

    def start(self) -> "Sampler":
        self._task = asyncio.create_task(self._run())
        return self

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            await self._task

    def window(self, since: int) -> "Sampled":
        """What was sampled from sample number `since` on."""
        return Sampled(
            rss_max={pid: max(v[since:], default=0) for pid, v in self.rss.items()},
            children_max={pid: max(v[since:], default=0) for pid, v in self.children.items()},
            connections=self.connections[since:],
        )

    def mark(self) -> int:
        return len(self.connections)


@dataclass
class Sampled:
    rss_max: dict[int, int]
    children_max: dict[int, int]
    connections: list[int]
