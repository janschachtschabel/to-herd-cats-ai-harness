"""The image holds what the final package ships (plan Schlusspaket Task 11, Step 1): the
demo's builders and its load (`app/demo`) and the skill library (`app/skill_library`
with its LICENSE and NOTICE), and nothing of `scripts` or `tests`.

Without Docker: the build context is read the way Docker reads `.dockerignore`
(moby's patternmatcher: patterns in order, the last that matches the path or one of
its parents decides, `!` takes back in, `*` within one segment, `**` across them),
and the Dockerfile must copy `backend/app` whole into the image's `/app/app`. CI
builds the image and asks it (`deploy/compose/smoke.sh`)."""

import re
from functools import cache
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
SHIPPED = ("backend/app/demo", "backend/app/skill_library")
NEVER = (
    "backend/scripts/demo_seed.py",
    "backend/scripts/skill_library_adapt.py",
    "backend/scripts/check_skill_library.py",
    "backend/tests/test_demo_load.py",
    "backend/tests/factories_demo.py",
)


@cache
def _patterns() -> tuple[tuple[bool, re.Pattern[str]], ...]:
    found = []
    for raw in (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        keep = line.startswith("!")
        found.append((keep, _regex(line.removeprefix("!").strip().strip("/"))))
    return tuple(found)


def _regex(pattern: str) -> re.Pattern[str]:
    out, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pattern.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pattern[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pattern[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile(f"^{out}$")


def in_context(path: str) -> bool:
    """Whether Docker sends this repository path (posix, relative) to the build."""
    parts = path.split("/")
    candidates = ["/".join(parts[: n + 1]) for n in range(len(parts))]
    excluded = False
    for keep, regex in _patterns():
        if any(regex.match(candidate) for candidate in candidates):
            excluded = not keep
    return not excluded


def _files(folder: str) -> list[str]:
    found = [
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / folder).rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    ]
    assert found, folder
    return found


def test_the_obsidian_plugin_reaches_the_build() -> None:
    """The app's build makes it from `frontend/obsidian`; its tests stay out."""
    files = [p for p in _files("frontend/obsidian") if not p.endswith(".test.ts")]
    assert "frontend/obsidian/vite.config.ts" in files
    assert [p for p in files if not in_context(p)] == []


@pytest.mark.parametrize("folder", SHIPPED)
def test_every_file_of_the_final_package_reaches_the_build(folder: str) -> None:
    missing = [path for path in _files(folder) if not in_context(path)]
    assert not missing, missing


def test_the_library_carries_its_licence_and_notice() -> None:
    for name in ("LICENSE", "NOTICE", "manifest.yaml"):
        path = f"backend/app/skill_library/{name}"
        assert (ROOT / path).is_file() and in_context(path), path


@pytest.mark.parametrize("path", NEVER)
def test_scripts_and_tests_stay_out(path: str) -> None:
    assert (ROOT / path).is_file(), path
    assert not in_context(path), path


def test_caches_stay_out() -> None:
    assert not in_context("backend/app/demo/__pycache__/build.cpython-313.pyc")


def test_the_dockerfile_copies_the_whole_app_into_the_image() -> None:
    """The Python stage copies `backend/app` to `/app/app` (WORKDIR /app), and the
    runtime takes `/app` of that stage, where `python -m app.launch` runs."""
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    python_stage = text.split("AS python", 1)[1].split("\nFROM ", 1)[0]
    assert re.search(r"^WORKDIR /app$", python_stage, re.M)
    assert re.search(r"^COPY backend/app \./app$", python_stage, re.M)
    runtime = text.rsplit("\nFROM ", 1)[1]
    assert re.search(r"^COPY --from=python /app /app$", runtime, re.M)
    assert 'ENTRYPOINT ["/usr/bin/tini", "--", "python", "-m", "app.launch"]' in runtime


def test_the_image_carries_the_products_licence_and_notices() -> None:
    """Review G5-9: the root LICENSE and NOTICE reach the build and the image's /app,
    and the bundled font's OFL-1.1 text travels with it (NOTICE names it)."""
    for path in ("LICENSE", "NOTICE"):
        assert (ROOT / path).is_file() and in_context(path), path
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    runtime = text.rsplit("\nFROM ", 1)[1]
    assert re.search(r"^COPY LICENSE NOTICE /app/$", runtime, re.M)
    font = "/src/frontend/node_modules/@fontsource-variable/inter/LICENSE"
    assert f"COPY --from=frontend {font} /app/licenses/inter-OFL-1.1.txt" in runtime
    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert "Inter" in notice and "SIL Open Font License" in notice
    assert "licenses/inter-OFL-1.1.txt" in notice


def test_the_image_carries_the_licence_of_tokenizers() -> None:
    """Ruling RA11-16: the wheel ships no licence text, so the image does."""
    path = "backend/licenses/tokenizers-Apache-2.0.txt"
    assert "Apache License" in (ROOT / path).read_text(encoding="utf-8")[:200]
    assert in_context(path)
    runtime = (ROOT / "Dockerfile").read_text(encoding="utf-8").rsplit("\nFROM ", 1)[1]
    assert re.search(rf"^COPY {path} /app/licenses/$", runtime, re.M)
    assert "licenses/tokenizers-Apache-2.0.txt" in (ROOT / "NOTICE").read_text(encoding="utf-8")
