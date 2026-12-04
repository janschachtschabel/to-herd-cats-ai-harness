"""The CalDAV stub of the tests as a process of its own, for the sync measurement (plan
M10 Task 23): `tests.support.caldav_stub_process`, https for `localhost` with a
certificate made for the run, its calendar „Arbeit“ filled over CalDAV."""

import asyncio
import ssl
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import httpx

from scripts.measure_calendar_procs import BACKEND

BASIC = "dXNlcjphcHAtcGFzc3dvcmQ="  # base64("user:app-password"), the stub's access
WORK = "/dav/calendars/anna/work/"


def stub_events(count: int, start: datetime) -> dict[str, bytes]:
    """The stub's events by file name: the same for the same count and start."""
    out = {}
    for n in range(count):
        at = start + timedelta(days=(n * 7) % 90, hours=8 + n % 9)
        end = at + timedelta(hours=1)
        rule = ["RRULE:FREQ=WEEKLY;COUNT=10"] if n % 5 == 0 else []
        lines = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//herd//Messung M10 Task 23//DE",
            "BEGIN:VEVENT",
            f"UID:sync-{n:04d}@messung.example",
            f"DTSTAMP:{start:%Y%m%dT%H%M%S}Z",
            f"DTSTART:{at:%Y%m%dT%H%M%S}Z",
            f"DTEND:{end:%Y%m%dT%H%M%S}Z",
            f"SUMMARY:Termin {n}",
            *rule,
            "END:VEVENT",
            "END:VCALENDAR",
            "",
        ]
        out[f"sync-{n:04d}.ics"] = "\r\n".join(lines).encode()
    return out


def _certificate(directory: Path) -> tuple[Path, Path]:
    script = (
        "import sys; from pathlib import Path;"
        " from tests.support.openai_stub import self_signed;"
        " self_signed(Path(sys.argv[1]), ['localhost'])"
    )
    subprocess.run([sys.executable, "-c", script, str(directory)], cwd=BACKEND, check=True)  # noqa: S603 - this interpreter, fixed arguments
    return directory / "stub-cert.pem", directory / "stub-key.pem"


def _spawn_stub(port: int, logs: Path, cert: Path, key: Path) -> subprocess.Popen[bytes]:
    with (logs / "stub.log").open("wb") as sink:
        process = subprocess.Popen(  # noqa: S603 - this interpreter, fixed arguments
            [
                sys.executable,
                "-m",
                "tests.support.caldav_stub_process",
                *("--port", str(port), "--certfile", str(cert), "--keyfile", str(key)),
            ],
            cwd=BACKEND,
            stdout=sink,
            stderr=subprocess.STDOUT,
        )
    return process


async def start_stub(port: int, logs: Path) -> tuple[subprocess.Popen[bytes], Path]:
    cert, key = _certificate(logs)
    process = _spawn_stub(port, logs, cert, key)
    context = ssl.create_default_context(cafile=str(cert))
    async with httpx.AsyncClient(verify=context, trust_env=False) as client:
        for _ in range(300):
            try:
                if (await client.get(f"https://localhost:{port}/_stub/log")).status_code == 200:
                    return process, cert
            except httpx.HTTPError:
                await asyncio.sleep(0.1)
    raise SystemExit("the CalDAV stub did not start")


async def put(port: int, cert: Path, bodies: dict[str, bytes]) -> None:
    context = ssl.create_default_context(cafile=str(cert))
    headers = {"Authorization": f"Basic {BASIC}", "Content-Type": "text/calendar"}
    async with httpx.AsyncClient(verify=context, trust_env=False, headers=headers) as client:
        for name, body in bodies.items():
            r = await client.put(f"https://localhost:{port}{WORK}{name}", content=body)
            r.raise_for_status()
