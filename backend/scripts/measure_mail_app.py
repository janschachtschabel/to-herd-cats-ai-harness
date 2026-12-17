"""Processes of the mail measurement (plan M11 Task 23): IMAP stubs as processes
(`tests.support.imap_stub_process`, https on an ephemeral port of `localhost`, each its
own CA), the API (`python -m app.launch`, `HERD_ROLE=api`) or a worker as production
runs them, trusting the stubs' CAs through `SSL_CERT_FILE` and reaching `localhost`
through `HERD_MAIL_ALLOWED_HOSTS`, and people signed in to the API over HTTP. Each
process is the measurement's own: started and stopped here, by its handle."""

import asyncio
import json
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from sqlalchemy import delete

from app.core.db import Database
from app.core.ratelimit import RateLimitHit
from scripts.measure_calendar_procs import BACKEND, Worker, ready, start_worker, stop
from scripts.measure_mail_seed import STUB_PASSWORD, STUB_USER, Endpoint

STUB_SECONDS = 30.0


@dataclass
class Stub:
    process: subprocess.Popen[bytes]
    port: int
    ca: Path

    @property
    def where(self) -> Endpoint:
        return Endpoint("localhost", self.port)


@dataclass
class Running:
    """What a measurement started, to be stopped whatever happens."""

    stubs: list[Stub] = field(default_factory=list)
    workers: list[Worker] = field(default_factory=list)

    def stop(self) -> None:
        for worker in self.workers:
            stop(worker)
        for stub in self.stubs:
            stub.process.terminate()
            try:
                stub.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                stub.process.kill()
                stub.process.wait()


@contextmanager
def running() -> Iterator[Running]:
    found = Running()
    try:
        yield found
    finally:
        found.stop()


async def start_stub(started: Running, logs: Path, *options: str) -> Stub:
    name = f"stub-{len(started.stubs)}.log"
    with (logs / name).open("wb") as errors:
        process = subprocess.Popen(  # noqa: S603, ASYNC220 - this interpreter, fixed arguments; it returns at once
            [
                sys.executable,
                "-m",
                "tests.support.imap_stub_process",
                f"--user={STUB_USER}",
                f"--password={STUB_PASSWORD}",  # it may begin with a dash
                *options,
            ],
            cwd=BACKEND,
            stdout=subprocess.PIPE,
            stderr=errors,
        )
    assert process.stdout is not None
    line = await asyncio.wait_for(asyncio.to_thread(process.stdout.readline), STUB_SECONDS)
    if not line:
        process.kill()
        raise SystemExit(f"an IMAP stub did not start: see {logs / name}")
    told = json.loads(line)
    stub = Stub(process, int(told["port"]), Path(told["ca"]))
    started.stubs.append(stub)
    return stub


def trust(stubs: list[Stub], logs: Path) -> Path:
    """One file of the stubs' certificates (each is its own CA)."""
    bundle = logs / "stubs-ca.pem"
    bundle.write_bytes(b"".join(stub.ca.read_bytes() for stub in stubs))
    return bundle


def mail_env(logs: Path, bundle: Path, **extra: str) -> dict[str, str]:
    return {
        "HERD_DATA_DIR": str(logs),
        "HERD_MAIL_ALLOWED_HOSTS": "localhost",
        "HERD_LOGIN_IP_RATE_LIMIT_PER_MINUTE": "1000",
        "SSL_CERT_FILE": str(bundle),
        **extra,
    }


async def start_process(
    started: Running, database_url: str, port: int, logs: Path, env: dict[str, str]
) -> Worker:
    """`HERD_ROLE` from `env` (`api` or `worker`); internal port `port`, public + 1000."""
    process = start_worker(database_url, port, logs, env)
    started.workers.append(process)
    await ready(process)
    return process


async def clear_limits(database: Database) -> None:
    """Earlier runs' rate-limit hits (sign-ins, inbox asks) go: each run starts afresh."""
    async with database.session_factory() as session, session.begin():
        await session.execute(delete(RateLimitHit))


async def signed_in(base: str, email: str, password: str) -> httpx.AsyncClient:
    client = httpx.AsyncClient(
        base_url=base,
        headers={"X-Requested-With": "herd"},
        trust_env=False,
        timeout=httpx.Timeout(120.0),
    )
    r = await client.post("/api/auth/login", json={"email": email, "password": password})
    if r.status_code != 200:
        await client.aclose()
        raise SystemExit(f"login: {r.status_code}")
    return client
