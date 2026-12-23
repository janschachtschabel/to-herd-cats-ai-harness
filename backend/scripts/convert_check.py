"""The role `convert` against real files with real Docling (plan M5 rest, task 8): what
the workflow Models runs inside the built image, and `tests/test_conversion_docling.py`
wherever Docling's environment lies.

    python -m scripts.convert_check SAMPLES MODELS [PAGES]

SAMPLES is what `scripts/convert_samples.py` made with PAGES pages (default 3), MODELS
the directory `fetch-docling-models` filled (`HERD_MODEL_DIR/docling`). Every file goes
through `docling_bounded.convert_docling` with the settings' limits, as in the role. It
prints a line per check, then pages per minute and the most memory and address space a
child took; exit 1 when a check failed."""

import asyncio
import contextlib
import os
import re
import sys
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field, replace
from pathlib import Path

from app.core.config import Settings
from app.modules.conversion.bounded import TooCostly
from app.modules.conversion.docling_bounded import CHILD, Limits, TooLarge, convert_docling
from app.modules.conversion.lanes import DOCLING_TYPES
from app.worker.conversion import docling_limits
from scripts.convert_samples import EXPECTED, SCRIPTED

_ENDINGS = {"document": ".docx", "sheet": ".xlsx", "presentation": ".pptx", "pdf": ".pdf"}
MIMES = {
    ending: next(mime for mime in DOCLING_TYPES if mime.endswith(word))
    for word, ending in _ENDINGS.items()
}
OFFICE = ("brief.docx", "zahlen.xlsx", "folien.pptx")
WITH_MODELS = tuple(name for name in EXPECTED if name not in OFFICE)
# A row of the table as a row: its cells beside each other, none lost.
ROW = re.compile(r"\|\s*Küche\s*\|\s*14,5\s*\|\s*2,60\s*\|")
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


async def converted(samples: Path, name: str, limits: Limits) -> list[str]:
    """What is wrong with the conversion of one sample."""
    try:
        found = await convert_docling(samples / name, MIMES[Path(name).suffix], limits)
    except (TooCostly, TooLarge) as error:
        return [type(error).__name__]
    problems = [f"without {word!r}" for word in EXPECTED[name] if word not in found.text]
    if name in TABLES and not ROW.search(found.text):
        problems.append("without the table's row")
    if found.truncated:
        problems.append("truncated")
    if SCRIPTED in found.text:
        problems.append("with the script's words")
    return problems


async def refused_when_long(samples: Path, limits: Limits) -> list[str]:
    began = time.monotonic()
    try:
        await convert_docling(samples / "lang.pdf", MIMES[".pdf"], limits)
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
            await convert_docling(
                samples / name, MIMES[Path(name).suffix], replace(limits, seconds=1)
            )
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
        print(f"{'FAILED' if problems else 'ok'}: {name} ({took:.1f} s) {'; '.join(problems)}")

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
    pages = int(argv[3]) if len(argv) == 4 else 3
    return asyncio.run(check(Path(argv[1]), limits, pages))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
