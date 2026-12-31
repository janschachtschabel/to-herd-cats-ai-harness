"""The role `convert` against real files with real Docling (plan M5 rest, task 8): what
the workflow Models runs inside the built image, and `tests/test_conversion_docling.py`
wherever Docling's environment lies.

    python -m scripts.convert_check SAMPLES MODELS [PAGES]

SAMPLES is what `scripts/convert_samples.py` made with PAGES pages (default 3), MODELS
the directory `fetch-docling-models` filled (`HERD_MODEL_DIR/docling`). Every file goes
through `docling_bounded.convert_docling` with the settings' limits, as in the role. It
prints a line per check, then pages per minute and the most memory and address space a
child took; exit 1 when a check failed. The samples may lie on a read-only mount: like
the role, it converts a copy in the role's own directory, after the role's own start."""

import asyncio
import contextlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path

from app.convert.main import hold_in
from app.core.config import Settings
from app.modules.conversion import docling_bounded
from app.modules.conversion.bounded import TooCostly
from app.modules.conversion.docling_bounded import (
    CHILD,
    Limits,
    TooLarge,
    convert_docling,
    spool,
)
from app.modules.conversion.lanes import DOCUMENT_TYPES
from app.modules.conversion.texts import Markdown
from app.worker.conversion import docling_limits
from scripts.convert_samples import EXPECTED, HEAD, ROWS, SCRIPTED

_ENDINGS = {"document": ".docx", "sheet": ".xlsx", "presentation": ".pptx", "pdf": ".pdf"}
MIMES = {
    ending: next(mime for mime in DOCUMENT_TYPES if mime.endswith(word))
    for word, ending in _ENDINGS.items()
}
OFFICE = ("brief.docx", "zahlen.xlsx", "folien.pptx")
WITH_MODELS = tuple(name for name in EXPECTED if name not in OFFICE)
LINES = 25  # of a failed child's last words
TABLES = ("bericht.pdf", *OFFICE)


@dataclass(slots=True)
class Peak:
    """The most a child of ours took, in MiB, sampled from /proc."""

    resident: int = 0
    address: int = 0
    seen: set[int] = field(default_factory=set)

    def sample(self) -> None:
        for path in Path("/proc").glob("[0-9]*/status"):
            with contextlib.suppress(OSError, KeyError, ValueError):
                if CHILD not in (path.parent / "cmdline").read_text().split("\0"):
                    continue
                lines = dict(
                    line.split(":", 1) for line in path.read_text().splitlines() if ":" in line
                )
                self.seen.add(int(path.parent.name))
                self.resident = max(self.resident, int(lines["VmHWM"].split()[0]) // 1024)
                self.address = max(self.address, int(lines["VmPeak"].split()[0]) // 1024)


@contextlib.asynccontextmanager
async def watching(peak: Peak) -> AsyncIterator[None]:
    async def watch() -> None:
        while True:
            peak.sample()
            await asyncio.sleep(0.05)

    task = asyncio.create_task(watch())
    try:
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


@contextlib.contextmanager
def spooled(sample: Path) -> Iterator[Path]:
    """A copy where the role puts the file it converts (re-check RC8-2)."""
    spool().mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=spool()) as copy:
        shutil.copyfile(sample, copy.name)
        yield Path(copy.name)


async def convert(sample: Path, limits: Limits) -> Markdown:
    with spooled(sample) as path:
        return await convert_docling(path, MIMES[sample.suffix], limits)


def said_by_a_child(sample: Path, limits: Limits) -> list[str]:
    """The end of what a second child says to the same file: the role itself throws that
    away (it may hold the file's words), these files are our own."""
    with spooled(sample) as path:
        ran = docling_bounded.run_once(path, MIMES[sample.suffix], limits, stderr=subprocess.PIPE)
    if ran is None:
        return ["no child, or none in time"]
    return [f"exit {ran.returncode}", *ran.stderr.decode(errors="replace").splitlines()[-LINES:]]


def missing(name: str, text: str) -> list[str]:
    """What a conversion of the sample lacks: words, and each row of its table as a row,
    its cells beside each other (review M5 MB5-5). A scan is judged by its words alone."""
    problems = [f"without {word!r}" for word in EXPECTED[name] if word not in text]
    for row in (HEAD, *ROWS) if name in TABLES else ():
        cells = r"\s*\|\s*".join(re.escape(cell) for cell in row)
        if not re.search(rf"^\|\s*{cells}\s*\|", text, re.M):
            problems.append(f"without the row {row}")
    return problems


async def converted(samples: Path, name: str, limits: Limits) -> list[str]:
    """What is wrong with the conversion of one sample."""
    try:
        found = await convert(samples / name, limits)
    except TooCostly:
        return ["TooCostly", *said_by_a_child(samples / name, limits)]
    except TooLarge:
        return ["TooLarge"]
    problems = missing(name, found.text)
    if found.truncated:
        problems.append("truncated")
    if SCRIPTED in found.text:
        problems.append("with the script's words")
    if problems:  # what it became: these files are our own
        tables = [line for line in found.text.splitlines() if line.startswith("|")]
        problems += tables[:LINES]
    return problems


async def refused_when_long(samples: Path, limits: Limits) -> list[str]:
    began = time.monotonic()
    try:
        await convert(samples / "lang.pdf", limits)
    except TooLarge:
        took = time.monotonic() - began
        return [f"after {took:.0f} s"] if took > 30 else []
    except TooCostly:
        return ["TooCostly"]
    return ["converted"]


async def ended_in_time(samples: Path, limits: Limits, name: str) -> list[str]:
    """A child beyond its wall time ends, and nothing of it stays."""
    peak = Peak()
    async with watching(peak):
        try:
            await convert(samples / name, replace(limits, seconds=1))
        except TooCostly:
            pass
        else:
            return ["converted within a second"]
    left = [pid for pid in peak.seen if os.path.exists(f"/proc/{pid}")]  # noqa: ASYNC240, PTH110
    return [f"{len(left)} process(es) left"] if left else []


async def check(samples: Path, limits: Limits, pages: int) -> int:
    failed = 0
    peak = Peak()
    speeds = []

    def tell(name: str, problems: list[str], took: float) -> None:
        nonlocal failed
        failed += bool(problems)
        print(f"{'FAILED' if problems else 'ok'}: {name} ({took:.1f} s) {'; '.join(problems[:2])}")
        print("".join(f"    {line}\n" for line in problems[2:]), end="")

    async with watching(peak):
        for name in EXPECTED:
            began = time.monotonic()
            problems = await converted(samples, name, limits)
            took = time.monotonic() - began
            tell(name, problems, took)
            if name in ("bericht.pdf", "scan.pdf"):
                speeds.append(f"{name}: {60 * pages / took:.1f} pages per minute")
    for title, attempt in (
        ("lang.pdf is refused", refused_when_long(samples, limits)),
        ("the wall time ends a child", ended_in_time(samples, limits, "scan.pdf")),
    ):
        began = time.monotonic()
        problems = await attempt
        tell(title, problems, time.monotonic() - began)
    print("\n".join(speeds))
    print(f"largest child: {peak.resident} MiB resident, {peak.address} MiB address space")
    print(f"limit: {limits.memory_mb} MiB address space, {limits.seconds} s")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4):
        print(__doc__, file=sys.stderr)
        return 2
    limits = replace(docling_limits(Settings()), models=Path(argv[2]))
    hold_in(limits)  # what it finds amiss it logs
    pages = int(argv[3]) if len(argv) == 4 else 3
    return asyncio.run(check(Path(argv[1]), limits, pages))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
