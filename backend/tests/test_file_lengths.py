"""Every `.py`, `.ts`, `.tsx` and `.mjs` file under `backend/app`, `frontend/src` and
`collab` stays within the line limit of CLAUDE.md ("Files ≤ 300 lines"); the frontend's
and collab's tests among them count too. Only generated files are left out, each by name
with its generator. Not held (plan Schlusspaket decision 17): `backend/tests`,
`backend/scripts` and `e2e` (review RW1-8).
"""

from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

LIMIT = 300
ROOTS = ("backend/app", "frontend/src", "collab")
SUFFIXES = {".py", ".ts", ".tsx", ".mjs"}
SKIPPED_DIRS = {"node_modules", "dist", "__pycache__"}
GENERATED = {"frontend/src/lib/api-types.ts"}  # npm run generate:api


def sources(roots: Iterable[str]) -> Iterable[Path]:
    for root in roots:
        for path in sorted((ROOT / root).rglob("*")):
            relative = path.relative_to(ROOT)
            if SKIPPED_DIRS.intersection(relative.parts):
                continue
            if path.suffix in SUFFIXES and path.is_file():
                yield path


def too_long(roots: Iterable[str], limit: int, generated: set[str]) -> list[str]:
    """Each file over ``limit`` lines as ``"<path> (<lines>)"``, by path."""
    found = []
    for path in sources(roots):
        relative = path.relative_to(ROOT).as_posix()
        if relative in generated:
            continue
        lines = len(path.read_text(encoding="utf-8").splitlines())
        if lines > limit:
            found.append(f"{relative} ({lines})")
    return found


def test_no_source_file_is_longer_than_the_limit() -> None:
    assert too_long(ROOTS, LIMIT, GENERATED) == []


def test_the_scan_finds_the_sources_and_the_generated_file_exists() -> None:
    # A wrong root or suffix would make the check above pass on nothing.
    found = {path.relative_to(ROOT).as_posix() for path in sources(ROOTS)}
    assert "backend/app/launch.py" in found
    assert "frontend/src/main.tsx" in found
    assert any(name.startswith("collab/") and name.endswith(".mjs") for name in found)
    assert not any("/node_modules/" in name for name in found)
    for name in GENERATED:
        assert (ROOT / name).is_file()
