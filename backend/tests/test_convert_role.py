"""The role `convert` (plan M5 rest, decision 12, task 8): the conversion loop of the lane
`docling` alone beside the internal port, never started without Docling's environment
and its models, its own bounds on what it takes, and an ordinary conversion's outcomes.
Docling's child is a stand-in here (`tests/support/docling_children.py`)."""

import asyncio
import json
import logging
import os
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app import launch
from app.convert import main as convert_main
from app.convert.main import ConvertServer, start_problem
from app.core.config import Settings, get_settings
from app.core.models_base import utcnow
from app.modules.conversion import (
    confinement,
    docling_bounded,
    docling_child,
    docling_models,
    leftovers,
)
from app.modules.conversion.docling_models import PinnedFile, PinnedModel
from app.modules.conversion.lanes import Lane
from app.modules.maintenance.cache import INACTIVE, maintenance_cache
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.worker import conversion
from app.worker.conversion import ConversionLoop, docling_limits
from tests.factories_conversion import conversion_of, uploaded
from tests.factories_mail_loop import Beside
from tests.factories_wiki import Wiki, new_page
from tests.real_db import RealDb
from tests.support.clock import SettableClock

PDF = b"%PDF-1.7\n"


@pytest.fixture
def models(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A model directory that lacks nothing of one small pinned model."""
    small = PinnedModel("a/b", "c" * 40, "apache-2.0", (PinnedFile("x", 1, blob="d" * 40),))
    monkeypatch.setattr(docling_models, "MODELS", (small,))
    folder = tmp_path / "models/docling"
    (folder / "a--b").mkdir(parents=True)
    (folder / "a--b/x").write_bytes(b"1")
    (folder / docling_models.MANIFEST).write_text(json.dumps(docling_models.manifest()))
    return tmp_path / "models"


@pytest.fixture
def role(monkeypatch: pytest.MonkeyPatch, models: Path, tmp_path: Path) -> Settings:
    settings = get_settings()
    monkeypatch.setattr(docling_bounded, "CHILD", "tests.support.docling_children")
    monkeypatch.setattr(settings, "convert_docling", True)
    monkeypatch.setattr(settings, "convert_docling_python", Path(sys.executable))
    monkeypatch.setattr(settings, "model_dir", models)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    return settings


@pytest.fixture
def clock() -> SettableClock:
    return SettableClock(utcnow() + timedelta(hours=1))


async def _row(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, what: bytes
) -> AttachmentConversion:
    page = await new_page(wiki.editor, wiki.space_id, "Bericht")
    body = await uploaded(wiki.editor, page, "bericht.pdf", PDF + what)
    loop = ConversionLoop(
        Beside(session),  # type: ignore[arg-type]
        clock=clock,
        paused=lambda: False,
        lane=Lane.DOCLING,
    )
    assert await loop.round() is True
    row = await conversion_of(session, str(body["id"]))
    assert row is not None
    return row


async def test_the_lane_is_converted_and_the_file_read_beside_the_data_directory(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, role: Settings, tmp_path: Path
) -> None:
    """The role mounts the attachments read only: it spools into its own /tmp."""
    row = await _row(wiki, session, clock, b"arguments")
    assert row.state == ConversionState.DONE and row.markdown is not None
    memory, _, ocr, given, mime, path = json.loads(row.markdown)
    assert (memory, ocr, mime) == (str(4096 * 1024**2), "1", "application/pdf")
    assert given == str(role.model_dir / "docling" if role.model_dir else None)
    assert Path(path).parent.parent == docling_bounded.spool() == tmp_path / "herd-convert"
    assert os.listdir(docling_bounded.spool()) == []  # nothing is left there


def test_a_start_clears_what_a_killed_role_left_and_nothing_else(
    tmp_path: Path, role: Settings
) -> None:
    """Review RA8-12: a container killed in the middle of a file leaves its copy and the
    job's directory, and in Kubernetes `/tmp` outlives it."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(tempfile, "tempdir", str(tmp_path))
        patch.setattr(confinement, "undumpable", lambda: None)  # not the test's own process
        patch.setattr(leftovers, "adopt", lambda: None)
        job = docling_bounded.spool() / "docling-abc"
        job.mkdir(parents=True)
        (job / "datei.pdf").write_bytes(b"x")
        (tmp_path / "someone-elses").write_bytes(b"y")
        convert_main.hold_in(docling_limits(role))
        assert sorted(os.listdir(tmp_path)) == ["herd-convert", "models", "someone-elses"]
        assert os.listdir(docling_bounded.spool()) == []
        convert_main.hold_in(docling_limits(role))  # nothing there: nothing to do


@pytest.mark.parametrize("known", [True, False])
def test_a_kernel_without_landlock_is_said_once_at_the_start(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    role: Settings,
    known: bool,
) -> None:
    """Review RA8-4: what the documents promise only with Landlock, the log says is missing."""
    closed: list[str] = []
    monkeypatch.setattr(confinement, "undumpable", lambda: closed.append("settings"))
    monkeypatch.setattr(leftovers, "adopt", lambda: closed.append("orphans"))
    monkeypatch.setattr(confinement, "available", lambda: known)
    with caplog.at_level(logging.WARNING, logger=convert_main.__name__):
        convert_main.hold_in(docling_limits(role))
    assert closed == ["settings", "orphans"]
    said = [r.getMessage() for r in caplog.records if r.name == convert_main.__name__]
    assert said == ([] if known else ["convert.landlock_missing"])


@pytest.mark.skipif(not confinement.available(), reason="a kernel without Landlock")
@pytest.mark.parametrize("refused", [False, True])
def test_rules_the_kernel_refuses_are_said_at_the_start(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    role: Settings,
    refused: bool,
) -> None:
    """Re-check RC8-9: else every file ends as `conversion.too_costly` and nobody knows why."""
    monkeypatch.setattr(confinement, "undumpable", lambda: None)
    monkeypatch.setattr(leftovers, "adopt", lambda: None)
    child = "tests.support.docling_refused" if refused else docling_child.__name__
    monkeypatch.setattr(docling_bounded, "CHILD", child)
    with caplog.at_level(logging.INFO, logger=convert_main.__name__):
        convert_main.hold_in(docling_limits(role))
    said = [r.getMessage() for r in caplog.records if r.name == convert_main.__name__]
    assert said == (["convert.landlock_refused"] if refused else [])
    assert os.listdir(docling_bounded.spool()) == []


@pytest.mark.parametrize(
    ("what", "code"),
    [
        (b"too large", "conversion.too_large"),
        (b"exit", "conversion.too_costly"),
        (b"empty", "conversion.empty"),
    ],
)
async def test_what_docling_does_not_convert_fails_with_the_known_codes(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    role: Settings,
    what: bytes,
    code: str,
) -> None:
    row = await _row(wiki, session, clock, what)
    assert (row.state, row.error_code) == (ConversionState.FAILED, code)


async def test_the_lane_has_a_size_of_its_own(
    wiki: Wiki,
    session: AsyncSession,
    clock: SettableClock,
    role: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(role, "convert_max_bytes", 1)  # the other lane's
    assert (await _row(wiki, session, clock, b"gut")).state == ConversionState.DONE
    monkeypatch.setattr(role, "convert_docling_max_bytes", 10)
    row = await _row(wiki, session, clock, b"gut")
    assert row.error_code == "conversion.too_large"


def test_the_lanes_lease_outlasts_its_wall_time() -> None:
    settings = Settings(convert_docling_seconds=3600)
    assert conversion.lease_for(settings, Lane.DOCLING) == timedelta(seconds=3660)
    assert conversion.lease_for(settings) == conversion.LEASE


def test_the_settings_are_decision_13s() -> None:
    settings = Settings()
    assert (
        settings.convert_docling_seconds,
        settings.convert_docling_memory_mb,
        settings.convert_docling_max_bytes,
        settings.convert_ocr,
        settings.convert_docling_python,
    ) == (300, 4096, 25 * 1024 * 1024, True, None)


def test_the_role_starts_only_with_doclings_environment_and_its_models(
    role: Settings, models: Path
) -> None:
    assert start_problem(role) is None
    (models / "docling/a--b/x").unlink()
    assert start_problem(role) == ("convert.models_missing", ["a--b/x"])
    gone = role.model_copy(update={"model_dir": None})
    assert start_problem(gone) == ("convert.models_missing", ["HERD_MODEL_DIR"])
    without = role.model_copy(update={"convert_docling_python": None})
    assert start_problem(without) == ("convert.docling_missing", ["HERD_CONVERT_DOCLING_PYTHON"])


def test_a_start_without_the_models_ends_with_its_code_said(
    role: Settings, models: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    (models / "docling/a--b/x").unlink()
    monkeypatch.setattr(role, "role", "convert")
    with caplog.at_level(logging.ERROR, logger=launch.__name__):
        with pytest.raises(SystemExit) as ended:
            launch.main()
    assert ended.value.code == launch.CONVERT_EXIT_CODE == 5
    [record] = [r for r in caplog.records if r.name == launch.__name__]
    assert record.getMessage() == "convert.models_missing"
    assert record.missing == ["a--b/x"]


def test_the_role_only_serves() -> None:
    assert launch.steps_for("convert") == ("serve",)


async def test_the_server_works_its_lane_until_it_is_told_to_stop(
    real_db: RealDb, role: Settings
) -> None:
    server = ConvertServer(real_db.database)
    assert server.loop.lane is Lane.DOCLING and server.ready is False
    try:
        serving = asyncio.create_task(server.serve())
        for _ in range(100):
            if server.ready:
                break
            await asyncio.sleep(0.05)
        assert server.ready
        server.should_exit = True
        await asyncio.wait_for(serving, timeout=10)
        assert server.ready is False
    finally:
        maintenance_cache().state = INACTIVE
