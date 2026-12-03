"""Review of M10 Task 23 (the measurement for the Steckbrief): proofs of its findings.
Each test fails on d494722; none needs a database or a server."""

import asyncio
import importlib.util
import random
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from scripts import measure_calendar_report as report

BACKEND = Path(__file__).resolve().parents[1]
COMPOSE = BACKEND.parent / "deploy" / "compose"

CHILD_PEAK = """
import asyncio
import random
from scripts import measure_calendar_import as measured

ballast = bytearray(300 * 1024 * 1024)
ballast[::4096] = b"x" * len(ballast[::4096])  # resident: this process holds 300 MiB


class Answer:
    status_code = 200

    def json(self):
        return {"created": 0, "updated": 0, "unchanged": 0, "skipped": {}}


async def post():
    child = await asyncio.create_subprocess_exec("true")  # a child of a few hundred KiB
    await child.wait()
    return Answer()


print(asyncio.run(measured._timed(post, "new", 0))["child_maxrss_kib"])
"""


def test_r23_1_the_child_peak_is_the_childs_own_not_the_measuring_process() -> None:
    """R23-1: `child_maxrss_kib` (the Steckbrief's „Kindprozess max“ 279–281 MiB) is
    `RUSAGE_CHILDREN.ru_maxrss`, which on Linux starts at the parent's resident set at
    the spawn (the exec folds the old address space's peak in): a child that needs
    next to nothing is reported as large as the process that measures."""
    run = subprocess.run(  # noqa: S603 - this interpreter, a fixed script
        [sys.executable, "-c", CHILD_PEAK], cwd=BACKEND, capture_output=True, text=True, check=True
    )
    peak_kib = int(run.stdout.split()[-1])
    assert peak_kib < 100 * 1024, f"`true` reported at {peak_kib / 1024:.0f} MiB"


def _compose(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, COMPOSE / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class _Answer:
    status_code = 200

    def json(self) -> dict[str, Any]:
        return {"items": [], "next_cursor": None}


class _Client:
    def get(self, *_: Any, **__: Any) -> _Answer:
        return _Answer()

    post = get


def test_r23_2_the_free_busy_person_stays_below_the_limit_as_the_readme_says() -> None:
    """R23-2: README and loadmix say a run "up to about 15 minutes at THINK 2 stays
    below" free/busy's 60 queries per person in 10 minutes. A free/busy person asks
    every second turn, a turn every 2 s on average: 150 in 10 minutes (the trial run
    recorded 129 in 90 s from 6 people, 143 each in 10 minutes), so from the fifth
    minute on every such call is a 429 and the scenario counts errors."""
    calendar = _compose("loadcalendar")
    asked: list[str] = []

    async def timed(name: str, request: Any) -> Any:
        asked.append(name)
        return request

    team = {"people": [{"id": str(n)} for n in range(5)], "calendar_id": "c"}
    rng = random.Random(1)  # noqa: S311 - a load mix, no secret

    async def ten_minutes() -> None:
        for turn in range(600 // 2):  # THINK 2: a turn every 2 s on average
            await calendar.act("freebusy", team, _Client(), rng, turn, timed)

    asyncio.run(ten_minutes())
    assert asked.count("freebusy") <= 60


def test_r23_3_a_reminder_run_that_fired_nothing_is_failed_not_a_crash() -> None:
    """R23-3: workers that never fire (they did not start, the wait ran out) leave no
    delays; the report then raises `ValueError` instead of saying the check failed."""
    data = {
        "due": 1000,
        "notifications": 0,
        "reminders_fired": 0,
        "workers": [{"sent": 0, "rss_start_kib": 1, "rss_max_kib": 1}],
        "connections": [3],
        "delays_s": [],
    }
    run = report.Run(command="reminders", data={"reminders": data})
    text, ok = report.render([run])
    assert not ok
    assert "exactly_once: FAILED" in text
