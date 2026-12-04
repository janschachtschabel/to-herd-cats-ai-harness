"""Reading an iCalendar file (or a CalDAV page of them, `parse_many_bounded`, review
R15-1) under hard limits (plan M10 task 7b, decision 10; re-check
M10 Task 7a, defence in depth): `reading.parse`'s counted budget is the first bound
(the same file always gets as far); this runs it in a child process
(`ical_child.py`) under a CPU-time limit (`HERD_CALENDAR_PARSE_CPU_SECONDS`) and an
address-space limit besides, which catch whatever the count does not model.

- The caller holds no transaction and no pooled connection meanwhile (an import reads
  the file after it ended its first transaction, `ical_router.py`); at most
  `import_gate.PARSE_SLOTS` children run per process, a bounded queue of later
  callers waits a bounded time (`import_gate.parsing`, else 429
  `calendar.import_busy`).
- The child gets the file on stdin and an environment without the process's settings
  (no `HERD_*` value, no secret reaches it); it answers JSON (`ical.transport`).
- A child that is killed (CPU time), runs out of memory, exits otherwise than 0, runs
  past `wall_seconds` or answers what `transport.load` refuses: 422
  `calendar.import_too_costly`, and nothing of it is kept. Only the outcome is logged
  (`calendar.parse_failed` with the exit status), never a byte of the file.
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

from app.core.errors import ValidationFailed
from app.modules.calendars import import_gate, zones
from app.modules.calendars.ical import pages, transport
from app.modules.calendars.ical.reading import Parsed

logger = logging.getLogger(__name__)

CHILD = "app.modules.calendars.ical_child"
PAGE_CHILD = "app.modules.calendars.ical_page_child"
MEMORY_BYTES = 1024 * 1024 * 1024  # the child's address space
# The directory `app` is imported from (the child runs `-m` with it as its first path).
_ROOT = Path(__file__).resolve().parents[3]


def too_costly() -> ValidationFailed:
    return ValidationFailed(
        "The file takes more than an import may spend to read", code="calendar.import_too_costly"
    )


def _environment() -> dict[str, str]:
    return {"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C.UTF-8"}


async def _end(child: asyncio.subprocess.Process) -> None:
    if child.returncode is None:
        child.kill()
        await child.wait()


async def _run(child_module: str, data: bytes, args: list[str], cpu_seconds: int) -> bytes:
    """The child's answer on stdout, under the gate and the limits (`too_costly` when
    it fails in any way)."""
    wall_seconds = cpu_seconds * 3 + 10  # a child that waits (it never should) ends too
    async with import_gate.parsing().slot():
        child = await asyncio.create_subprocess_exec(
            sys.executable,
            "-E",
            "-s",
            "-m",
            child_module,
            *args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            cwd=_ROOT,
            env=_environment(),
        )
        try:
            async with asyncio.timeout(wall_seconds):
                answer, _ = await child.communicate(data)
        except TimeoutError:
            await _end(child)
            logger.warning("calendar.parse_failed", extra={"returncode": child.returncode})
            raise too_costly() from None
        except BaseException:  # the caller went away: the child is never left running
            await _end(child)
            raise
    if child.returncode != 0:
        logger.warning("calendar.parse_failed", extra={"returncode": child.returncode})
        raise too_costly()
    return answer


async def parse_bounded(
    data: bytes,
    *,
    default_zone: str,
    limit: int,
    cpu_seconds: int,
    memory_bytes: int = MEMORY_BYTES,
) -> Parsed:
    """`reading.parse(data, default_zone=, limit=)` in a child under the limits."""
    zones.zone(default_zone)  # an unknown zone is the caller's error, as for `parse`
    args = [default_zone, str(limit), str(cpu_seconds), str(memory_bytes)]
    answer = await _run(CHILD, data, args, cpu_seconds)
    try:
        return transport.load(answer)
    except transport.TransportError:
        logger.warning("calendar.parse_failed", extra={"returncode": 0})
        raise too_costly() from None


async def parse_many_bounded(
    bodies: list[bytes],
    *,
    default_zone: str,
    limit: int,
    cpu_seconds: int,
    memory_bytes: int = MEMORY_BYTES,
) -> list[Parsed]:
    """`pages.parse_many` (one budget for all the bodies: a CalDAV page, review R15-1)
    in a child under the limits; one `Parsed` per body, in their order."""
    zones.zone(default_zone)
    args = [default_zone, str(limit), str(cpu_seconds), str(memory_bytes)]
    answer = await _run(PAGE_CHILD, pages.frame(bodies), args, cpu_seconds)
    try:
        parsed = [transport.load(part) for part in pages.unframe(answer)]
    except (transport.TransportError, ValueError):
        logger.warning("calendar.parse_failed", extra={"returncode": 0})
        raise too_costly() from None
    if len(parsed) != len(bodies):
        logger.warning("calendar.parse_failed", extra={"returncode": 0})
        raise too_costly()
    return parsed
