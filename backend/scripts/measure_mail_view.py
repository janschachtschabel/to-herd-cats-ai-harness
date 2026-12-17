"""The mail view under load (plan M11 Task 23, decision 2): `view`, `memory` and
`hanging`, each against IMAP stubs as processes and the API as a process of its own
(`measure_mail_app`), every call over HTTP as the browser makes it.

- `view`: `VIEW_PEOPLE` (20) people, each with a mailbox on one stub (60 mails of 8 KiB,
  each connection answered after `report.STUB_DELAY_MS`), all begin at the same instant
  and then, `CYCLES` times, list the inbox (50 entries) and read one mail of it, waiting
  `THINK` seconds (drawn, seeded) before each next action.
- `memory`: 8 people, 8 calls at once for `ROUNDS` rounds: 4 download the attachment of
  a mail of just under `HERD_MAIL_MAX_BYTES` (25 MiB; the largest attachment such a
  mail holds, `ATTACHMENT_SHARE` of it), 2 read a 2 MiB mail, 2 list the inbox. The
  API's resident set is sampled every 0.25 s from before the first round (after one
  warm-up of each call) to the end; `rss_growth_mib` is its peak less that start.
- `hanging`: 8 people whose mailboxes sit on 8 servers that never answer (each a stub
  of its own) each list their inbox at once; a second later 10 other people make 50 ordinary calls (list,
  read, …, 5 each, `THINK` apart) on the stub of `view`.
A first list and read by one person warms the API up before anything is recorded."""

import argparse
import asyncio
import os
import random
import secrets
import shutil
import tempfile
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import httpx
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.db import Database
from scripts.measure_calendar_app import context_of, migrated
from scripts.measure_calendar_procs import SECRET_KEY, Sampler
from scripts.measure_mail_app import (
    Running,
    Stub,
    clear_limits,
    mail_env,
    running,
    signed_in,
    start_process,
    start_stub,
    trust,
)
from scripts.measure_mail_report import STUB_DELAY_MS
from scripts.measure_mail_seed import Endpoint, Person, people, personal_mailbox

VIEW_PEOPLE, CYCLES = 20, 10
THINK = (0.5, 2.0)
ROUNDS = 5
MAX_BYTES = 25 * 1024 * 1024  # HERD_MAIL_MAX_BYTES' default
ATTACHMENT_SHARE = 0.73  # base64 and its line ends make a mail of just under MAX_BYTES
TEXT_BYTES = 2 * 1024 * 1024
HANGING, ORDINARY_PEOPLE, ORDINARY_EACH = 8, 10, 5
PASSWORD = secrets.token_urlsafe(16)  # the measured people's, this run's

type Call = dict[str, Any]


async def timed(work: Callable[[], Awaitable[httpx.Response]]) -> tuple[Call, httpx.Response]:
    started = time.perf_counter()
    r = await work()
    return {"ms": (time.perf_counter() - started) * 1000, "status": r.status_code}, r


class Reader:
    def __init__(self, client: httpx.AsyncClient, mailbox_id: Any) -> None:
        self.client, self.base = client, f"/api/mailboxes/{mailbox_id}/messages"

    async def inbox(self) -> tuple[Call, list[dict[str, Any]]]:
        call, r = await timed(lambda: self.client.get(self.base, params={"limit": 50}))
        return call, (r.json()["items"] if r.status_code == 200 else [])

    async def read(self, remote_id: str) -> tuple[Call, dict[str, Any]]:
        call, r = await timed(lambda: self.client.get(f"{self.base}/{remote_id}"))
        return call, (r.json() if r.status_code == 200 else {})

    async def download(self, remote_id: str, index: int) -> Call:
        """The whole attachment; a body shorter than its `Content-Length` is a failure
        (599). `bytes` is what came."""
        started, got = time.perf_counter(), 0
        url = f"{self.base}/{remote_id}/attachments/{index}"
        async with self.client.stream("GET", url) as r:
            async for chunk in r.aiter_bytes():
                got += len(chunk)
        whole = r.status_code != 200 or got == int(r.headers.get("content-length", -1))
        ms = (time.perf_counter() - started) * 1000
        return {"ms": ms, "status": r.status_code if whole else 599, "bytes": got}


async def _readers(database: Database, base: str, stubs: list[Endpoint]) -> list[Reader]:
    """One person per stub given (a mailbox there), signed in."""
    async with database.session_factory() as session, session.begin():
        _, made = await people(session, len(stubs), PASSWORD)
        for person, where in zip(made, stubs, strict=True):
            await personal_mailbox(session, person, where)
    return [await _reader(base, p) for p in made]


async def _reader(base: str, person: Person) -> Reader:
    return Reader(await signed_in(base, person.email, PASSWORD), person.mailbox_id)


async def _warm(reader: Reader) -> list[dict[str, Any]]:
    _, items = await reader.inbox()
    if not items:
        raise SystemExit("the warm-up found no mail: see the API's log")
    await reader.read(items[0]["remote_id"])
    return items


async def view(readers: list[Reader], rng: random.Random) -> dict[str, list[Call]]:
    cases: dict[str, list[Call]] = {"view_list": [], "view_read": []}
    start = asyncio.Event()
    thinks = [[rng.uniform(*THINK) for _ in range(2 * CYCLES)] for _ in readers]

    async def person(reader: Reader, waits: list[float]) -> None:
        await start.wait()
        items: list[dict[str, Any]] = []
        for cycle in range(CYCLES):
            call, listed = await reader.inbox()
            items = listed or items  # a refused list leaves the last one on the screen
            cases["view_list"].append(call)
            await asyncio.sleep(waits[2 * cycle])
            if items:
                read, _ = await reader.read(items[cycle % len(items)]["remote_id"])
                cases["view_read"].append(read)
            await asyncio.sleep(waits[2 * cycle + 1])

    tasks = [asyncio.create_task(person(r, w)) for r, w in zip(readers, thinks, strict=True)]
    start.set()
    await asyncio.gather(*tasks)
    return cases


def refusals(cases: dict[str, list[Call]]) -> dict[str, float]:
    """Calls not answered 200, by case and status (shown, not gated)."""
    found: dict[str, float] = {}
    for case, calls in cases.items():
        for call in calls:
            if call["status"] != 200:
                key = f"{case}_{call['status']}"
                found[key] = found.get(key, 0.0) + 1
    return found


async def memory(
    readers: list[Reader], sampler: Sampler, pid: int
) -> tuple[list[Call], dict[str, float]]:
    items = await _warm(readers[0])
    big = next(i for i in items if i["size"] > TEXT_BYTES * 2)
    text = next(i for i in items if TEXT_BYTES // 2 < i["size"] <= TEXT_BYTES * 2)
    _, opened = await readers[0].read(big["remote_id"])
    attachment = opened["attachments"][0]
    warm = await readers[0].download(big["remote_id"], attachment["index"])
    await asyncio.sleep(1.0)
    mark, calls = sampler.mark(), []
    await asyncio.sleep(0.5)
    base = min(sampler.rss[pid][mark:] or [0])

    async def one(n: int, reader: Reader) -> Call:
        if n < 4:
            return await reader.download(big["remote_id"], attachment["index"])
        if n < 6:
            return (await reader.read(text["remote_id"]))[0]
        return (await reader.inbox())[0]

    for _ in range(ROUNDS):
        calls += await asyncio.gather(*(one(n, r) for n, r in enumerate(readers)))
    await asyncio.sleep(0.5)
    sampled = sampler.window(mark)
    peak = sampled.rss_max.get(pid, 0)
    values = {
        "rss_start_mib": base / 1024,
        "rss_peak_mib": peak / 1024,
        "rss_growth_mib": (peak - base) / 1024,
        "children_peak_mib": sampled.children_max.get(pid, 0) / 1024,
        "attachment_mib": warm.get("bytes", 0) / 2**20,
        "mail_mib": big["size"] / 2**20,
        "failed_calls": float(sum(c["status"] != 200 for c in calls)),
    }
    return calls, values


async def hanging(
    hung: list[Reader], ordinary: list[Reader], rng: random.Random
) -> dict[str, list[Call]]:
    cases: dict[str, list[Call]] = {"hanging": [], "ordinary": []}

    async def hang(reader: Reader) -> None:
        cases["hanging"].append((await reader.inbox())[0])

    async def person(reader: Reader) -> None:
        await asyncio.sleep(1.0)
        items: list[dict[str, Any]] = []
        for n in range(ORDINARY_EACH):
            if n % 2 == 0 or not items:
                call, items = await reader.inbox()
            else:
                call, _ = await reader.read(items[n % len(items)]["remote_id"])
            cases["ordinary"].append(call)
            await asyncio.sleep(rng.uniform(*THINK))

    await asyncio.gather(*(hang(r) for r in hung), *(person(r) for r in ordinary))
    return cases


async def _api(
    started: Running, args: argparse.Namespace, logs: Path, stubs: list[Stub]
) -> tuple[str, int]:
    env = mail_env(logs, trust(stubs, logs), HERD_ROLE="api")
    api = await start_process(started, args.database_url, args.port, logs, env)
    return f"http://127.0.0.1:{args.port + 1000}", api.pid


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    os.environ["HERD_SECRET_KEY"] = SECRET_KEY
    get_settings().secret_key = SecretStr(SECRET_KEY)  # the connectors' `enc:` passwords
    database = Database(args.database_url)
    await migrated(database)
    await clear_limits(database)
    logs = Path(tempfile.mkdtemp(prefix="measure-mail-"))
    context = await context_of(database, args.head)
    rng = random.Random(11)  # noqa: S311 - the same think times every run, no secret
    delay = ("--delay-ms", str(STUB_DELAY_MS))
    result: dict[str, Any] = {"cases": {}, "values": {}}
    with running() as started:
        stub = await start_stub(started, logs, *delay, "--mails", "60")
        stubs = [stub]
        if args.command == "memory":
            stubs = [
                await start_stub(
                    started,
                    logs,
                    *delay,
                    "--mails",
                    "10",
                    "--text-bytes",
                    str(TEXT_BYTES),
                    "--attachment-bytes",
                    str(int(MAX_BYTES * ATTACHMENT_SHARE)),
                )
            ]
        if args.command == "hanging":
            stubs += [await start_stub(started, logs, "--mode", "silent") for _ in range(HANGING)]
        base, pid = await _api(started, args, logs, stubs)
        if args.command == "view":
            readers = await _readers(database, base, [stub.where] * VIEW_PEOPLE)
            await _warm(readers[0])
            result["cases"] = await view(readers, rng)
            result["values"] = refusals(result["cases"])
        elif args.command == "memory":
            readers = await _readers(database, base, [stubs[0].where] * 8)
            sampler = Sampler(args.database_url, [pid]).start()
            calls, result["values"] = await memory(readers, sampler, pid)
            await sampler.stop()
            result["cases"] = {"memory_calls": calls}
        else:
            ordinary = await _readers(database, base, [stub.where] * ORDINARY_PEOPLE)
            hung = await _readers(database, base, [s.where for s in stubs[1:]])
            await _warm(ordinary[0])
            result["cases"] = await hanging(hung, ordinary, rng)
            result["values"] = refusals(result["cases"])
            readers = ordinary + hung
        for reader in readers:
            await reader.client.aclose()
    await database.dispose()
    shutil.rmtree(logs, ignore_errors=True)
    context["load_average_after"] = round(os.getloadavg()[0], 2)
    context["stub_delay_ms"] = STUB_DELAY_MS
    return {"context": context, **result}
