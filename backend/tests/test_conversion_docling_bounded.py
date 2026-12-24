"""Docling's child under its limits (plan M5 rest, decision 13, task 8): one file per
child, a wall time that ends the child and whatever it started, an environment without
the process's settings and offline, an Office archive judged by its directory before a
child starts, and nothing left behind. The child itself is a stand-in here."""

import asyncio
import io
import json
import logging
import os
import subprocess
import sys
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from app.modules.conversion import docling_bounded, leftovers
from app.modules.conversion.bounded import TooCostly
from app.modules.conversion.docling_bounded import Limits, TooLarge, convert_docling
from scripts import convert_check

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture
def limits(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Limits:
    monkeypatch.setattr(docling_bounded, "CHILD", "tests.support.docling_children")
    models = tmp_path / "models"
    return Limits(Path(sys.executable), models, seconds=30, memory_mb=4096, ocr=True)


def _file(tmp_path: Path, what: str | bytes) -> Path:
    path = tmp_path / "spool/ohne-endung"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(what if isinstance(what, bytes) else what.encode())
    return path


def _left(tmp_path: Path) -> list[str]:
    return [path.name for path in (tmp_path / "spool").iterdir()]


async def test_the_child_gets_its_arguments_and_a_name_that_says_the_type(
    tmp_path: Path, limits: Limits
) -> None:
    found = await convert_docling(_file(tmp_path, "arguments"), PDF, replace(limits, ocr=False))
    memory, max_chars, ocr, models, mime, path = json.loads(found.text)
    assert (int(memory), ocr, models, mime) == (4096 * 1024**2, "0", str(limits.models), PDF)
    assert int(max_chars) == 200_000 and path.endswith(".pdf")  # Docling asks the name
    assert _left(tmp_path) == ["ohne-endung"]  # the job's own directory is gone


async def test_the_child_is_offline_and_sees_no_setting(
    tmp_path: Path, limits: Limits, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HERD_SECRET_KEY", "geheim")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.test")
    given = json.loads((await convert_docling(_file(tmp_path, "environment"), PDF, limits)).text)
    assert (given["HF_HUB_OFFLINE"], given["TRANSFORMERS_OFFLINE"]) == ("1", "1")
    assert given["HOME"] == given["TMPDIR"] and Path(given["TMPDIR"]).parent.name == "spool"
    assert not [name for name in given if name.startswith("HERD_") or "PROXY" in name.upper()]


async def test_the_wall_time_ends_the_child_and_what_it_started_and_the_next_job_runs(
    tmp_path: Path, limits: Limits, caplog: pytest.LogCaptureFixture
) -> None:
    said = tmp_path / "pid"
    short = replace(limits, seconds=2)
    with caplog.at_level(logging.WARNING, logger="app.modules.conversion.bounded"):
        with pytest.raises(TooCostly):
            await convert_docling(_file(tmp_path, f"hang {said}"), PDF, short)
    assert [r.getMessage() for r in caplog.records] == ["conversion.child_failed"]
    for _ in range(50):
        if not _alive(int(said.read_text())):
            break
        await asyncio.sleep(0.1)
    assert not _alive(int(said.read_text()))
    assert _left(tmp_path) == ["ohne-endung"]
    assert (await convert_docling(_file(tmp_path, "gut"), PDF, limits)).text == "Umgewandelt"


def _alive(pid: int) -> bool:
    try:
        state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except FileNotFoundError:
        return False
    return state != "Z"


async def test_what_a_child_started_ends_with_it_when_it_dies_by_itself(
    tmp_path: Path, limits: Limits
) -> None:
    """Review RA8-6: a `tesseract` whose Docling is gone would read on beside the next file."""
    said = tmp_path / "pid"
    with pytest.raises(TooCostly):
        await convert_docling(_file(tmp_path, f"dies {said}"), PDF, limits)
    for _ in range(50):
        if not _alive(int(said.read_text())):
            break
        await asyncio.sleep(0.1)
    assert not _alive(int(said.read_text()))


async def test_what_left_the_childs_group_ends_too(tmp_path: Path, limits: Limits) -> None:
    """Re-check RC8-5: a process in a session of its own, which `killpg` does not reach."""
    said = tmp_path / "pid"
    beside = subprocess.Popen(["/bin/sleep", "60"])  # noqa: ASYNC220
    leftovers.adopt()
    try:
        found = await convert_docling(_file(tmp_path, f"leaves {said}"), PDF, limits)
        assert found.text == "Umgewandelt"
        assert not _alive(int(said.read_text()))
        assert beside.poll() is None  # what was there before is nobody's leftover
    finally:
        leftovers.adopt(False)
        beside.kill()
        beside.wait()


async def test_a_process_that_adopts_nobody_ends_nobody(tmp_path: Path, limits: Limits) -> None:
    """Outside the role (the tests, a script) orphans are not ours to judge."""
    assert leftovers.children() == set()
    said = tmp_path / "pid"
    await convert_docling(_file(tmp_path, f"leaves {said}"), PDF, limits)
    assert _alive(int(said.read_text()))
    os.kill(int(said.read_text()), 9)


async def test_a_file_of_too_many_pages_is_too_large(tmp_path: Path, limits: Limits) -> None:
    with pytest.raises(TooLarge):
        await convert_docling(_file(tmp_path, "too large"), PDF, limits)


@pytest.mark.parametrize("how", ["exit", "garbage"])
async def test_any_other_end_is_too_costly(tmp_path: Path, limits: Limits, how: str) -> None:
    with pytest.raises(TooCostly):
        await convert_docling(_file(tmp_path, how), PDF, limits)


async def test_an_interpreter_that_is_not_there_is_too_costly(
    tmp_path: Path, limits: Limits
) -> None:
    gone = replace(limits, python=tmp_path / "python")
    with pytest.raises(TooCostly):
        await convert_docling(_file(tmp_path, "gut"), PDF, gone)


def _archive(entries: int, size: int = 0) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as made:
        for number in range(entries):
            made.writestr(f"word/{number}.xml", b"\0" * size)
    return buffer.getvalue()


@pytest.mark.parametrize(("entries", "size"), [(5001, 0), (3, 70 * 1024 * 1024)])
async def test_a_zip_bomb_is_too_large_before_a_child_starts(
    tmp_path: Path, limits: Limits, monkeypatch: pytest.MonkeyPatch, entries: int, size: int
) -> None:
    async def spawned(*args: object, **kwargs: object) -> None:
        raise AssertionError("a child started")

    monkeypatch.setattr(asyncio, "create_subprocess_exec", spawned)
    with pytest.raises(TooLarge):
        await convert_docling(_file(tmp_path, _archive(entries, size)), DOCX, limits)


async def test_an_office_file_that_is_no_archive_is_too_costly(
    tmp_path: Path, limits: Limits
) -> None:
    with pytest.raises(TooCostly):
        await convert_docling(_file(tmp_path, b"PK\x03\x04 kaputt"), DOCX, limits)


async def test_a_type_of_the_other_lane_is_refused(tmp_path: Path, limits: Limits) -> None:
    with pytest.raises(ValueError):
        await convert_docling(_file(tmp_path, "gut"), "text/plain", limits)


async def test_a_caller_that_goes_away_leaves_no_child(tmp_path: Path, limits: Limits) -> None:
    said = tmp_path / "pid"
    task = asyncio.create_task(convert_docling(_file(tmp_path, f"hang {said}"), PDF, limits))
    for _ in range(200):
        if said.exists() and said.read_text():
            break
        await asyncio.sleep(0.05)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(0.2)
    assert not _alive(int(said.read_text()))
    assert _left(tmp_path) == ["ohne-endung"]


def test_the_check_in_the_image_shows_why_a_child_failed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, limits: Limits
) -> None:
    """The role throws a child's words away (they may hold the file's); of our own samples
    they are the only way to see in the workflow what went wrong."""
    monkeypatch.setattr(docling_bounded, "CHILD", "tests.support.docling_refused")
    sample = tmp_path / "bericht.pdf"
    sample.write_bytes(b"gut")
    said = convert_check.said_by_a_child(sample, limits)
    assert said[0] == "exit 1"
    assert "landlock_add_rule" in said[-1]
