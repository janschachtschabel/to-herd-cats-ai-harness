"""Converting a file under hard limits (plan M5 rest, decision 7): the register's
converter runs in a child process (`child.py`) under a CPU-time limit
(`HERD_CONVERT_CPU_SECONDS`, given by the caller) and an address-space limit besides,
as `mail/mime_bounded.py` does for mails, so a hostile file binds neither the worker's
event loop nor its GIL, and a crash ends only that child.

- The caller holds no transaction and no pooled connection meanwhile (U4); at most
  `SLOTS` (1: a child converting a file of 5 MiB peaks near 150 MiB, one of 25 MiB
  near 700 MiB, and the worker's memory limit holds one beside the worker, review M5
  RA3-4) children run per process and event loop, `QUEUE` more callers wait at most
  `WAIT_SECONDS` (`core/slot_gate.py`), else `Busy`.
- The child gets an environment without the process's settings (only `PATH` and
  `LC_ALL`: no `HERD_*` value, no secret) and reads the spooled file itself; its answer
  (`transport.py`) is read up to `answer_bytes(max_chars)`.
- A child that is killed (CPU time), runs out of memory, exits otherwise than 0, runs
  past its wall time (`WALL_FACTOR` times its CPU time), answers more than that or what
  `transport` refuses: `TooCostly`, and nothing of it is kept. So is everything else
  that ends a child without an answer, though the file may be blameless: a spooled file
  that is gone, a child killed from outside (the OOM killer, a signal at shutdown), an
  interpreter that fails, a spawn that fails (`OSError`: no interpreter, no process or
  pipe left; review M5 RA1-8). Task 3 records each as `conversion.too_costly`. Only
  the outcome is logged (`conversion.child_failed` with the exit status), never a byte
  of the file (U1).
- A child that says the file asks for a password (`PROTECTED`) is `PasswordNeeded`, one that
  says it holds too much (`TOO_LARGE`) `office_limits.TooLarge`.
- A type the child does not convert (`lanes.CONVERTIBLE` holds what it does: Drive's Google
  types are registered in process only) is `ValueError` before a child starts."""

import asyncio
import logging
import os
import sys
from pathlib import Path
from weakref import WeakKeyDictionary

from app.core.slot_gate import SlotGate
from app.modules.conversion import office_limits, texts, transport
from app.modules.conversion.lanes import CONVERTIBLE, DOCUMENT_TYPES
from app.modules.conversion.registry import Markdown

logger = logging.getLogger(__name__)

CHILD = "app.modules.conversion.child"
# The child's exit statuses for a file that asks for a password, or beyond `office_limits`.
PROTECTED, TOO_LARGE = 4, 5
MEMORY_BYTES = 1024 * 1024 * 1024  # the child's address space
# For a PDF or Office file, which is read piece by piece: with the worker itself (at most
# 250 MiB) this stays within the 512 MiB the chart gives it, whatever the file does.
DOCUMENT_MEMORY_BYTES = 256 * 1024 * 1024
SLOTS = 1  # one child per process: the worker's memory holds one (review M5 RA3-4)
QUEUE = 8
WAIT_SECONDS = 10.0
WALL_FACTOR = 2  # the child's wall time: this many times its CPU time
_READ = 64 * 1024
# The directory `app` is imported from (the child runs `-m` with it as its first path).
ROOT = Path(__file__).resolve().parents[3]


class TooCostly(Exception):
    """The file takes more than its converter may spend, or the child failed."""


class PasswordNeeded(Exception):  # noqa: N818 (an outcome)
    """The file asks for a password."""


class Busy(Exception):
    """Every child slot is taken and the queue is full, or the wait was too long."""


_GATES: "WeakKeyDictionary[asyncio.AbstractEventLoop, SlotGate]" = WeakKeyDictionary()


def gate() -> SlotGate:
    """The gate of the running event loop (a semaphore belongs to one loop)."""
    loop = asyncio.get_running_loop()
    found = _GATES.get(loop)
    if found is None:
        found = _GATES[loop] = SlotGate(SLOTS, QUEUE, WAIT_SECONDS, busy=Busy)
    return found


def answer_bytes(max_chars: int) -> int:
    """The most an answer may take: four bytes a character and 1 MiB besides."""
    return 4 * max_chars + 1024 * 1024


def _environment() -> dict[str, str]:
    return {"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C.UTF-8"}


async def _end(child: asyncio.subprocess.Process) -> None:
    if child.returncode is None:
        child.kill()
        await child.wait()


def child_failed(returncode: int | None) -> TooCostly:
    logger.warning("conversion.child_failed", extra={"returncode": returncode})
    return TooCostly()


async def read_answer(stream: asyncio.StreamReader, limit: int) -> bytes:
    chunks: list[bytes] = []
    size = 0
    while chunk := await stream.read(_READ):
        size += len(chunk)
        if size > limit:
            raise TooCostly()
        chunks.append(chunk)
    return b"".join(chunks)


async def _spawn(args: list[str]) -> asyncio.subprocess.Process:
    return await asyncio.create_subprocess_exec(
        sys.executable,
        "-E",
        "-s",
        "-m",
        CHILD,
        *args,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        cwd=ROOT,
        env=_environment(),
    )


async def _run(args: list[str], cpu_seconds: int, limit: int) -> bytes:
    """The child's answer on stdout, under the gate and the limits."""
    async with gate().slot():
        try:
            child = await _spawn(args)
        except OSError:  # no interpreter, no process left, no pipe
            raise child_failed(None) from None
        assert child.stdout is not None
        try:
            async with asyncio.timeout(cpu_seconds * WALL_FACTOR):
                answer = await read_answer(child.stdout, limit)
                await child.wait()
        except (TimeoutError, TooCostly):
            await _end(child)
            raise child_failed(child.returncode) from None
        except BaseException:  # the caller went away: the child is never left running
            await _end(child)
            raise
    if child.returncode == PROTECTED:
        raise PasswordNeeded
    if child.returncode == TOO_LARGE:
        raise office_limits.TooLarge
    if child.returncode != 0:
        raise child_failed(child.returncode)
    return answer


async def convert_bounded(
    path: Path, mime: str, *, cpu_seconds: int, max_chars: int = texts.MAX_CHARS
) -> Markdown:
    """The file at `path` (spooled, at most `HERD_CONVERT_MAX_BYTES`) as Markdown of at
    most `max_chars` characters, converted in a child under the limits."""
    if mime not in CONVERTIBLE:  # also a type only registered in process (Drive's)
        raise ValueError("no converter for this type in a child")
    memory = DOCUMENT_MEMORY_BYTES if mime in DOCUMENT_TYPES else MEMORY_BYTES
    args = [str(cpu_seconds), str(memory), str(max_chars), mime, str(path)]
    answer = await _run(args, cpu_seconds, answer_bytes(max_chars))
    try:
        return transport.load(answer, max_chars=max_chars)
    except transport.TransportError:
        raise child_failed(0) from None
