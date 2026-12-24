"""Ending what a conversion's child left running (re-check of M5 task 8, RC8-5).

`docling_bounded` ends the child's process group. A process that opened a session of its
own is in no group of it and would run on beyond the time limit. So the role `convert`
adopts orphans (`adopt`, at its start): such a process then becomes its child, not that
of the container's first process, and `end` kills and reaps every child that was not
there before the conversion. The role converts one file at a time and starts nothing
else meanwhile. A process that adopts nobody (a test, a script) ends nobody.

`end` gives up after `SECONDS`: a program that forks faster than it is killed is bounded
by the container's own limits alone, and `conversion.child_left` says so."""

import asyncio
import ctypes
import logging
import os
import signal
import time
from contextlib import suppress
from pathlib import Path

from app.modules.conversion import confinement

logger = logging.getLogger(__name__)

SECONDS = 5.0
_PR_SET_CHILD_SUBREAPER, _PR_GET_CHILD_SUBREAPER = 36, 37


def adopt(wanted: bool = True) -> None:
    confinement.prctl(_PR_SET_CHILD_SUBREAPER, ctypes.c_ulong(wanted))


def _adopts() -> bool:
    found = ctypes.c_int(0)
    confinement.prctl(_PR_GET_CHILD_SUBREAPER, ctypes.byref(found))
    return found.value != 0


def children() -> set[int]:
    """The processes whose parent this one is, ended ones included; none unless it adopts."""
    if not _adopts():
        return set()
    me = os.getpid()
    found = set()
    for stat in Path("/proc").glob("[0-9]*/stat"):
        with suppress(OSError):  # gone meanwhile
            # "pid (name) state parent ...": the name may hold spaces and brackets
            if int(stat.read_text(errors="replace").rpartition(")")[2].split()[1]) == me:
                found.add(int(stat.parent.name))
    return found


def _kill(left: set[int]) -> None:
    for pid in left:
        with suppress(ProcessLookupError, ChildProcessError):
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, os.WNOHANG)  # reaped now, or on the next look


async def end(known: set[int]) -> None:
    """Every child that is not in `known`, and what it leaves behind in its turn."""
    until = time.monotonic() + SECONDS
    while left := children() - known:
        if time.monotonic() > until:
            logger.warning("conversion.child_left", extra={"count": len(left)})
            return
        _kill(left)
        await asyncio.sleep(0.01)
