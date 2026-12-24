"""The browser tests' stand-in for the embedding model (plan M5 rest Task 13,
`tests/support/e2e_embedder.py`): there only while the harness's file is, found by the
app the way a fetched model is, and its question in other words lies near its answer.
That it never reaches an installation is the launcher's guard (`test_e2e_clock.py`)."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from app.core.config import Settings
from app.modules.search import embedder, model
from app.modules.search.hybrid import AGENT_SIMILARITY, MIN_SIMILARITY
from tests.support import e2e_clock, e2e_embedder

QUESTION = "Was tun bei Fieber und Husten?"
PAGE = "Krankmeldung\n\nWer arbeitsunfähig ist, meldet sich bis neun Uhr bei der Teamleitung."
OTHER = "Kantine\n\nHeute gibt es Suppe und Brot, morgen Nudeln mit Salat und einen Nachtisch."


@pytest.fixture
def present(tmp_path: Path) -> Iterator[Path]:
    marker = tmp_path / "present"
    embedder.forget()
    undo = e2e_embedder.install(marker)
    yield marker
    undo()
    embedder.forget()


def _settings(directory: Path) -> Settings:
    return Settings(model_dir=directory, role="all")


def test_there_while_its_file_is_as_a_model_fetched_later(present: Path) -> None:
    settings = _settings(present.parent)
    assert embedder.problem(present.parent) == "search.model_missing"
    assert embedder.loaded(settings) is None
    present.touch()
    assert embedder.problem(present.parent) is None
    embedder.RETRY_SECONDS = 0.0  # no second's wait here; `present` puts the real one back
    found = embedder.loaded(settings)
    assert found is not None and found.name == model.NAME
    assert embedder.at_hand(settings) == (found, True)


def test_no_directory_is_no_model(present: Path) -> None:
    present.touch()
    assert embedder.problem(None) == "search.model_missing"
    assert embedder.load(None) is None


def test_other_words_for_the_same_lie_near(present: Path) -> None:
    present.touch()
    found = embedder.load(present.parent)
    assert found is not None
    (question,) = found.embed([QUESTION], query=True)
    page, other = found.embed([PAGE, OTHER], query=False)
    near = sum(a * b for a, b in zip(question, page, strict=True))
    far = sum(a * b for a, b in zip(question, other, strict=True))
    assert near >= AGENT_SIMILARITY and far < MIN_SIMILARITY, (near, far)


def test_undone_the_real_functions_are_back(tmp_path: Path) -> None:
    before = (embedder.problem, embedder.load, embedder.RETRY_SECONDS)
    undo = e2e_embedder.install(tmp_path / "present")
    assert embedder.load is not before[1] and embedder.RETRY_SECONDS < before[2]
    undo()
    assert (embedder.problem, embedder.load, embedder.RETRY_SECONDS) == before


def test_the_launcher_installs_it_only_when_named(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    seen: list[Path] = []
    monkeypatch.setattr(e2e_embedder, "install", seen.append)
    monkeypatch.setattr("app.launch.main", lambda: None)
    monkeypatch.setenv("HERD_ENVIRONMENT", "development")
    monkeypatch.setenv(e2e_clock.CLOCK_FILE, str(tmp_path / "offset"))
    monkeypatch.setattr(e2e_clock, "install", lambda path: lambda: None)
    monkeypatch.delenv(e2e_embedder.PRESENT, raising=False)
    e2e_clock.main()
    assert seen == []
    monkeypatch.setenv(e2e_embedder.PRESENT, str(tmp_path / "present"))
    e2e_clock.main()
    assert seen == [tmp_path / "present"]


def test_nothing_in_the_app_knows_it() -> None:
    root = Path(__file__).resolve().parents[1] / "app"
    for source in root.rglob("*.py"):
        text = source.read_text()
        assert "e2e_embedder" not in text and e2e_embedder.PRESENT not in text, source
