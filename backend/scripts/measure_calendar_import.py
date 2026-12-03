"""Importing a `.ics` of 5,000 events over the real route (plan M10 Task 23).

    HERD_MEASURE_DATABASE_URL=… uv run python -m scripts.measure_calendar import \
        --out run.json [--events 5000]

One person of her own in the installation's organisation (the one that signs in,
`measure_calendar_people`) and a local calendar in her personal space
(she administers the space, so she may import); the file (`ics_file`, the same every
time) holds `--events` events of a mixture: 78 % single events over a year from the
anchor (Europe/Berlin with its VTIMEZONE, some in UTC), 7 % all-day, 15 % weekly series
with `COUNT`; one in ten with two attendees (addresses) and one in five with an alarm.
`POST /api/calendars/{id}/import` of the public app in this process (over ASGI): the
route spools and parses the file in a child (`ical_bounded`, under its rlimits) and
writes in one transaction. Two imports: `new` (every event made) and `again` (the same
file into the same calendar: matched by UID, written over or left as it is).

Recorded per import: the answer (created, updated, unchanged, skipped), the duration,
this process's resident set before and at most (sampled every `EVERY` seconds in a
thread: the API's share) and the parse child's own peak (its `VmHWM`, sampled in the
same thread while it runs; `ru_maxrss` of the children would start at this process's
resident set, review R23-1).
"""

import argparse
import os
import random
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.clock import SystemClock
from app.core.db import Database, set_database
from app.core.heap import freeze_startup_heap
from scripts.measure_calendar_app import context_of, migrated, signed_in
from scripts.measure_calendar_events import ANCHOR
from scripts.measure_calendar_people import calendar_of, organisation
from scripts.measure_calendar_procs import children_peak_kib, rss_kib

EVERY = 0.02
VTIMEZONE = [
    "BEGIN:VTIMEZONE",
    "TZID:Europe/Berlin",
    "BEGIN:DAYLIGHT",
    "TZOFFSETFROM:+0100",
    "TZOFFSETTO:+0200",
    "TZNAME:CEST",
    "DTSTART:19700329T020000",
    "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU",
    "END:DAYLIGHT",
    "BEGIN:STANDARD",
    "TZOFFSETFROM:+0200",
    "TZOFFSETTO:+0100",
    "TZNAME:CET",
    "DTSTART:19701025T030000",
    "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU",
    "END:STANDARD",
    "END:VTIMEZONE",
]


def _event(rng: random.Random, n: int) -> list[str]:
    day = ANCHOR + timedelta(days=rng.randint(-180, 180))
    lines = [
        "BEGIN:VEVENT",
        f"UID:import-{n:05d}@messung.example",
        "DTSTAMP:20261101T080000Z",
        f"SUMMARY:Termin {n}",
        f"DESCRIPTION:Beschreibung des Termins {n} mit etwas Text.",
    ]
    roll = rng.random()
    if roll < 0.07:
        first = day.date()
        lines += [
            f"DTSTART;VALUE=DATE:{first:%Y%m%d}",
            f"DTEND;VALUE=DATE:{first + timedelta(days=1):%Y%m%d}",
            "TRANSP:TRANSPARENT",
        ]
    else:
        start = datetime(day.year, day.month, day.day, rng.randint(7, 17), rng.choice((0, 30)))
        end = start + timedelta(minutes=rng.choice((30, 60, 90)))
        if rng.random() < 0.2:
            lines += [f"DTSTART:{start:%Y%m%dT%H%M%S}Z", f"DTEND:{end:%Y%m%dT%H%M%S}Z"]
        else:
            lines += [
                f"DTSTART;TZID=Europe/Berlin:{start:%Y%m%dT%H%M%S}",
                f"DTEND;TZID=Europe/Berlin:{end:%Y%m%dT%H%M%S}",
            ]
        if roll > 0.85:
            lines.append(f"RRULE:FREQ=WEEKLY;COUNT={rng.randint(4, 40)}")
    if rng.random() < 0.1:
        lines += [
            f"ORGANIZER;CN=Extern:mailto:orga{n}@extern.example",
            f"ATTENDEE;CN=Gast A;PARTSTAT=ACCEPTED:mailto:a{n}@extern.example",
            f"ATTENDEE;CN=Gast B;PARTSTAT=NEEDS-ACTION:mailto:b{n}@extern.example",
        ]
    if rng.random() < 0.2:
        lines += ["BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT15M", "END:VALARM"]
    return [*lines, "END:VEVENT"]


def ics_file(events: int) -> bytes:
    """The measured file: the same every time for the same number of events."""
    rng = random.Random(23)  # noqa: S311 - the same file every time, no secret
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//herd//Messung M10 Task 23//DE"]
    lines += VTIMEZONE
    for n in range(events):
        lines += _event(rng, n)
    lines.append("END:VCALENDAR")
    return ("\r\n".join(lines) + "\r\n").encode()


class Peak:
    """The largest resident set of this process while it runs, and the largest own peak
    of a child of it (the parse), both in KiB, sampled every `EVERY` seconds."""

    def __init__(self) -> None:
        self.peak = rss_kib(os.getpid())
        self.children = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self) -> None:
        while not self._stop.wait(EVERY):
            self.peak = max(self.peak, rss_kib(os.getpid()))
            self.children = max(self.children, children_peak_kib(os.getpid()))

    def __enter__(self) -> "Peak":
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self._thread.join()
        self.peak = max(self.peak, rss_kib(os.getpid()))


async def _timed(post: Callable[[], Any], name: str, events: int) -> dict[str, Any]:
    before = rss_kib(os.getpid())
    with Peak() as peak:
        started = time.perf_counter()
        r = await post()
        seconds = time.perf_counter() - started
    found = r.json() if r.status_code == 200 else {}
    skipped = found.get("skipped", {})
    print(f"{name}: {r.status_code} in {seconds:.1f} s, skipped {skipped}", flush=True)
    return {
        "name": name,
        "events": events,
        "status": r.status_code,
        "created": found.get("created", 0),
        "updated": found.get("updated", 0),
        "unchanged": found.get("unchanged", 0),
        "skipped": sum(skipped.values()),
        "skipped_codes": skipped,
        "seconds": seconds,
        "api_rss_before_kib": before,
        "api_rss_max_kib": peak.peak,
        "child_maxrss_kib": peak.children,  # its own VmHWM; 0: no sample caught it
    }


async def measure(args: argparse.Namespace) -> dict[str, Any]:
    database = Database(args.database_url)
    set_database(database)  # the public app's sessions
    await migrated(database)
    context = await context_of(database, args.head)
    async with database.session_factory() as session, session.begin():
        org_id, (person,) = await organisation(
            session, "Import", 1, SystemClock().now(), signs_in=True
        )
        calendar = await calendar_of(session, org_id, person.space_id, name="Import")
    client = await signed_in(database, person.user)
    freeze_startup_heap()  # as `app.launch` does once its apps exist
    body = ics_file(args.events)
    context["file_bytes"] = len(body)

    async def post() -> Any:
        return await client.post(
            f"/api/calendars/{calendar.id}/import",
            content=body,
            headers={"Content-Type": "text/calendar"},
            timeout=600,
        )

    imports = [
        await _timed(post, "new", args.events),
        await _timed(post, "again", args.events),
    ]
    await client.aclose()
    await database.dispose()
    context["load_average_after"] = round(os.getloadavg()[0], 2)
    context["measured_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    return {"context": context, "imports": imports}
