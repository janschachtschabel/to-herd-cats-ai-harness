"""The attachment conversion measured for the Steckbrief (plan M5 rest Task 7): `FILES`
(200) attachments of `FILE_BYTES` (200 KiB) each, a quarter each of text, Markdown, CSV
and HTML, converted by one worker process as production runs it (`HERD_ROLE=worker`,
`worker/conversion.ConversionLoop`, one child at a time), on a database of the
measurement's own.

    export HERD_MEASURE_DATABASE_URL=postgresql+asyncpg://herd:…@localhost:5433/herd_measure_x
    uv run python -m scripts.measure_conversion --out run.json [--port 22600]

The targets are fixed here, before any run (`TARGETS`; the plan's): every file done
within 120 s of the worker's wake, the worker's resident set grown by at most 50 MiB
over its idle state while it converts, one conversion's child at most 300 MiB at its
peak, and no file failed. A run exits 1 on a miss and writes it into the file.

How: the files are stored through `AttachmentService.add` (as an upload stores them,
without the virus scan) into a data directory of the run's, which the worker reads as
its `HERD_DATA_DIR`; their conversions are made due an hour ahead, so the worker idles
while its resident set is sampled (`IDLE_SECONDS`); then all are made due at once and
the outbox's channel is notified, as an upload's commit does. `seconds` is from that
instant to the last `converted_at`. The worker's samples (`measure_calendar_procs.
Sampler`, every 0.25 s) miss a child shorter than that, so the child's peak is measured
apart: each kind's file once more in a child run exactly as `conversion/bounded.py`
runs it, read by `RUSAGE_CHILDREN` in a process whose only child it is."""

import argparse
import asyncio
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

from pydantic import SecretStr
from sqlalchemy import func, select, text, update

from app.core.actor import Actor
from app.core.config import get_settings
from app.core.db import Database
from app.core.outbox import OUTBOX_CHANNEL
from app.core.principal import Principal
from app.core.storage import LocalStorage
from app.modules.conversion import bounded
from app.modules.conversion.texts import MAX_CHARS
from app.modules.spaces.models import Space
from app.modules.wiki.attachments import AttachmentService
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.service import PageService
from scripts.measure_calendar_app import MARK, URL_VARIABLE, context_of, database_url, migrated
from scripts.measure_calendar_procs import SECRET_KEY, Sampler, ready, start_worker, stop
from scripts.measure_mail_seed import people

FILES, FILE_BYTES = 200, 200 * 1024
TARGETS = {"seconds": 120.0, "worker_growth_mib": 50.0, "child_peak_mib": 300.0, "failed": 0.0}
IDLE_SECONDS, EVERY, GIVE_UP_SECONDS = 5.0, 0.5, 900.0
CPU_SECONDS = 20  # HERD_CONVERT_CPU_SECONDS' default, the child's limit


@dataclass(frozen=True)
class File:
    name: str
    mime: str
    data: bytes


def _filled(head: str, line: str, tail: str, n: int) -> bytes:
    """`head`, numbered `line`s, `tail`, exactly `FILE_BYTES` long (ASCII)."""
    body, i = [head], 0
    size = len(head) + len(tail)
    while True:
        piece = line.format(n=n, i=i)
        if size + len(piece) > FILE_BYTES:
            break
        body.append(piece)
        size += len(piece)
        i += 1
    body.append(" " * (FILE_BYTES - size))
    return ("".join(body) + tail).encode()


def file_of(n: int) -> File:
    """The `n`th file: text, Markdown, CSV, HTML by turns; unique by `n`."""
    match n % 4:
        case 0:
            line = "Zeile {i} der Datei {n}: Lieferung, Lager und Rechnung im Wechsel.\n"
            return File(f"notiz-{n:03d}.txt", "text/plain", _filled("", line, "", n))
        case 1:
            line = "## Abschnitt {i}\n\nText {n}.{i} mit *Betonung* und [Link](https://example.org/{i}).\n\n"
            return File(
                f"seite-{n:03d}.md", "text/markdown", _filled(f"# Datei {n}\n\n", line, "", n)
            )
        case 2:
            line = "{n}-{i},Kunde {i},Lager {n},{i}.50\n"
            return File(
                f"tabelle-{n:03d}.csv", "text/csv", _filled("Nr,Name,Ort,Betrag\n", line, "", n)
            )
        case _:
            head = f"<!doctype html><html><head><title>Datei {n}</title></head><body>\n"
            line = "<p>Absatz {i} in <strong>Datei {n}</strong> mit <a href='https://example.org/{i}'>Link</a>.</p>\n"
            return File(
                f"bericht-{n:03d}.html", "text/html", _filled(head, line, "</body></html>\n", n)
            )


def misses(values: dict[str, float]) -> list[str]:
    """The targets a run missed (a value left out is missed)."""
    return [name for name, most in TARGETS.items() if values.get(name, float("inf")) > most]


_PEAK = """
import resource, subprocess, sys
quiet, env = subprocess.DEVNULL, {"PATH": "", "LC_ALL": "C.UTF-8"}
done = subprocess.run(sys.argv[1:], stdout=quiet, env=env)
print(done.returncode, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
"""


def child_peak_mib(path: Path, mime: str) -> float:
    """One conversion's child as `bounded` runs it; its peak resident set in MiB."""
    child = [sys.executable, "-E", "-s", "-m", bounded.CHILD]
    args = [str(CPU_SECONDS), str(bounded.MEMORY_BYTES), str(MAX_CHARS), mime, str(path)]
    found = subprocess.run(  # noqa: S603 - this interpreter, fixed arguments
        [sys.executable, "-c", _PEAK, *child, *args],
        cwd=Path(bounded.__file__).resolve().parents[3],  # as bounded's _ROOT
        capture_output=True,
        text=True,
        check=True,
    )
    returncode, kib = found.stdout.split()
    if returncode != "0":
        raise SystemExit(f"the child failed on {mime}: {returncode}")
    return int(kib) / 1024


async def _chunks(data: bytes) -> AsyncIterator[bytes]:
    yield data


async def _seed(database: Database, data_dir: Path) -> list[uuid.UUID]:
    """The files on one page of a person's own space, their conversions due later."""
    async with database.session_factory() as session:
        _, (person,) = await people(session, 1, uuid.uuid4().hex)
        user = person.user
        actor = Actor(user.org_id, Principal.user(user.id), user.system_role, frozenset())
        space_id = await session.scalar(select(Space.id).where(Space.owner_user_id == user.id))
        assert space_id is not None
        page = await PageService(session).create(actor, space_id, None, "Messung Umwandlung")
        files = AttachmentService(session, LocalStorage(data_dir))
        ids = []
        for n in range(FILES):
            made = file_of(n)
            added = await files.add(actor, page.id, made.name, _chunks(made.data))
            ids.append(added.id)
        await session.execute(
            update(AttachmentConversion)
            .where(AttachmentConversion.attachment_id.in_(ids))
            .values(next_attempt_at=func.now() + timedelta(hours=1))
        )
        await session.commit()
    return ids


async def _states(database: Database, ids: list[uuid.UUID]) -> dict[str, Any]:
    async with database.session_factory() as session:
        rows = (
            await session.execute(
                select(
                    AttachmentConversion.state,
                    func.count(),
                    func.max(AttachmentConversion.converted_at),
                )
                .where(AttachmentConversion.attachment_id.in_(ids))
                .group_by(AttachmentConversion.state)
            )
        ).all()
    return {str(state): (int(count), last) for state, count, last in rows}


async def _convert(
    args: argparse.Namespace, database: Database, ids: list[uuid.UUID], data_dir: Path
) -> dict[str, float]:
    worker = start_worker(args.database_url, args.port, data_dir, {"HERD_DATA_DIR": str(data_dir)})
    try:
        await ready(worker)
        sampler = Sampler(args.database_url, [worker.pid]).start()
        await asyncio.sleep(IDLE_SECONDS)
        idle = statistics.median(sampler.rss.get(worker.pid, [0]))
        busy_from = sampler.mark()
        async with database.session_factory() as session, session.begin():
            await session.execute(
                update(AttachmentConversion)
                .where(AttachmentConversion.attachment_id.in_(ids))
                .values(next_attempt_at=func.now())
            )
            woken = await session.scalar(select(func.now()))
            await session.execute(
                text("SELECT pg_notify(:channel, '')"), {"channel": OUTBOX_CHANNEL}
            )
        loop = asyncio.get_running_loop()
        begun = loop.time()
        states: dict[str, Any] = {}
        while loop.time() - begun < GIVE_UP_SECONDS:
            states = await _states(database, ids)
            if ConversionState.QUEUED.value not in states:
                break
            await asyncio.sleep(EVERY)
        await sampler.stop()
        sampled = sampler.window(busy_from)
    finally:
        stop(worker)
    lasts = [last for _, last in states.values() if last is not None]
    seconds = (max(lasts) - woken).total_seconds() if lasts and woken else GIVE_UP_SECONDS
    queued = states.get(ConversionState.QUEUED.value, (0, None))[0]
    return {
        "seconds": seconds if not queued else GIVE_UP_SECONDS,
        "done": float(states.get(ConversionState.DONE.value, (0, None))[0]),
        "failed": float(states.get(ConversionState.FAILED.value, (0, None))[0] + queued),
        "worker_idle_mib": idle / 1024,
        "worker_peak_mib": sampled.rss_max.get(worker.pid, 0) / 1024,
        "worker_growth_mib": (sampled.rss_max.get(worker.pid, 0) - idle) / 1024,
        "child_sampled_mib": sampled.children_max.get(worker.pid, 0) / 1024,
        "connections_max": float(max(sampled.connections, default=0)),
    }


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    os.environ["HERD_SECRET_KEY"] = SECRET_KEY
    settings = get_settings()
    settings.secret_key = SecretStr(SECRET_KEY)
    data_dir = Path(tempfile.mkdtemp(prefix="measure-conversion-"))
    settings.data_dir = data_dir  # the spool of `add`
    database = Database(args.database_url)
    try:
        await migrated(database)
        context = await context_of(database, args.head)
        ids = await _seed(database, data_dir)
        values = await _convert(args, database, ids, data_dir)
        peaks = {}
        for n in range(4):
            made = file_of(n)
            path = data_dir / made.name
            path.write_bytes(made.data)
            peaks[made.mime] = child_peak_mib(path, made.mime)
        values["child_peak_mib"] = max(peaks.values())
    finally:
        await database.dispose()
        shutil.rmtree(data_dir, ignore_errors=True)
    context.update(
        files=FILES,
        file_bytes=FILE_BYTES,
        load_average_after=round(os.getloadavg()[0], 2),
        child_peaks_mib={mime: round(mib, 1) for mime, mib in peaks.items()},
    )
    return {"context": context, "targets": TARGETS, "values": values, "misses": misses(values)}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--out", required=True)
    parser.add_argument("--port", type=int, default=22600, help="the worker's internal port")
    parser.add_argument(
        "--own-database",
        action="store_true",
        help=f"take {URL_VARIABLE} although its name holds no {MARK!r} (yours alone)",
    )
    args = parser.parse_args()
    args.database_url = database_url(os.environ, own_database=args.own_database)
    head = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],  # noqa: S607 - git from PATH, as a developer runs it
        capture_output=True,
        text=True,
        check=False,
    )
    args.head = head.stdout.strip()
    measured = asyncio.run(measure(args))
    Path(args.out).write_text(json.dumps(measured, indent=1, default=str))
    print(json.dumps({"values": measured["values"], "misses": measured["misses"]}, indent=1))
    if measured["misses"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
