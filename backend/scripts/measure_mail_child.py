"""Reading a 2 MiB mail in the reader's child (plan M11 Task 23, decision 13): `CALLS`
reads, one after the other, of a text and an HTML part of 1 MiB each
(`imap_stub_process.alternative`) through `mime_bounded.read_bounded`, as the inbox
reads a mail it shows: each call timed, and the child's own peak (`VmHWM`) sampled every
`EVERY` seconds by a thread while it runs (`measure_calendar_procs.children_peak_kib`).
No database, no server."""

import argparse
import os
import threading
import time
from datetime import UTC, datetime
from typing import Any

from app.core.config import get_settings
from app.modules.mail.mime_bounded import read_bounded
from scripts.measure_calendar_procs import children_peak_kib
from tests.support.imap_stub_process import alternative

CALLS, WARM_UP = 60, 3
SIZE = 2 * 1024 * 1024
EVERY = 0.005


class Peaks:
    def __init__(self) -> None:
        self.peak = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        pid = os.getpid()
        while not self._stop.wait(EVERY):
            self.peak = max(self.peak, children_peak_kib(pid))

    def __enter__(self) -> "Peaks":
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self._thread.join()


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    raw = alternative(1, datetime.now(UTC), SIZE)
    settings = get_settings()
    for _ in range(WARM_UP):
        await read_bounded(raw, settings, complete=True)
    calls = []
    with Peaks() as peaks:
        for _ in range(CALLS):
            started = time.perf_counter()
            read = await read_bounded(raw, settings, complete=True)
            ms = (time.perf_counter() - started) * 1000
            calls.append({"ms": ms, "status": 200 if read.text else 500})
    context = {
        "cpus": os.cpu_count(),
        "head": args.head,
        "mail_bytes": len(raw),
        "started": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    return {
        "context": context,
        "cases": {"child_read": calls},
        "values": {"child_peak_mib": peaks.peak / 1024},
    }
