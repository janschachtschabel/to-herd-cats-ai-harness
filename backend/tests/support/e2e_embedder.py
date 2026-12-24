"""A stand-in for the embedding model in the browser tests (plan M5 rest Task 13): with
HERD_E2E_EMBEDDER set, the launcher (`tests/support/e2e_clock.py`) lets the app find
`FakeEmbedder` where it looks for the model fetched into HERD_MODEL_DIR, for as long as
the file that variable names is there; the harness makes it (`POST /model` on its
control port), so one run shows the search without a model and with one.

Only `embedder.problem` and `embedder.load` are replaced: loading once per process, the
index loop, the generation and the search are the app's own. As with the real model, one
fetched later is found without a restart (here within a second, `RETRY_SECONDS`), and a
process that loaded it keeps it until it ends.

`FakeEmbedder` lays texts near each other that share words. Here the words of one group
of `MEANINGS` count as one, so a question in other words finds its answer; how well the
real model does that is measured in the workflow „Models“, never here. Nothing under
`app/` knows this module; the image never contains it.
"""

import os
import re
from collections.abc import Callable
from pathlib import Path

from app.modules.search import embedder
from app.modules.search.embedder import Embedder
from tests.support.fake_embedder import FakeEmbedder

PRESENT = "HERD_E2E_EMBEDDER"
RETRY_SECONDS = 1.0
MEANINGS = {
    "krankheit": ("fieber", "husten", "krankmeldung", "arbeitsunfähig", "attest", "arztpraxis"),
}
_GROUP = {word: group for group, words in MEANINGS.items() for word in words}
_WORD = re.compile(r"\w+")


class SynonymEmbedder(FakeEmbedder):
    def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
        return super().embed([_grouped(text) for text in texts], query=query)


def _grouped(text: str) -> str:
    return _WORD.sub(lambda m: _GROUP.get(m[0].lower(), m[0]), text)


def install(present: Path) -> Callable[[], None]:
    """The stand-in while the file `present` is there; returns the undo (for tests of
    this module)."""
    held = (embedder.problem, embedder.load, embedder.RETRY_SECONDS)

    def problem(directory: Path | None) -> str | None:
        there = directory is not None and present.exists()
        return None if there else "search.model_missing"

    def load(directory: Path | None, *, role: str = "worker") -> Embedder | None:
        return SynonymEmbedder() if problem(directory) is None else None

    embedder.problem, embedder.load = problem, load
    embedder.RETRY_SECONDS = RETRY_SECONDS

    def undo() -> None:
        embedder.problem, embedder.load, embedder.RETRY_SECONDS = held

    return undo


def install_from_env() -> None:
    """`install` when HERD_E2E_EMBEDDER is set; nothing otherwise."""
    if present := os.environ.get(PRESENT):
        install(Path(present))
