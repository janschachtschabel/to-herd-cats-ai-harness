"""The semantic index on savepoints of the test's connection (plan M5 rest, task 11):
`indexing` gives an `Indexing` whose loop runs the deterministic stand-in model
(`support/fake_embedder.py`) at a clock an hour ahead (jobs written now are due)."""

import json
import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.models_base import utcnow
from app.modules.search import index_metrics, model
from app.modules.search.chunk_models import EmbeddingIndex, IndexJob, SearchChunk
from app.worker.indexing import IndexLoop
from tests.factories_mail_loop import Beside
from tests.support.clock import SettableClock
from tests.support.fake_embedder import FakeEmbedder

__all__ = ["Indexing", "indexing", "model_dir"]


class Indexing:
    def __init__(self, session: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> None:
        self.session = session
        self.model: FakeEmbedder | None = FakeEmbedder()
        self.clock = SettableClock(utcnow() + timedelta(hours=1))
        self.outcomes: list[str] = []
        original = index_metrics.counted

        def counted(outcome: str) -> None:
            original(outcome)
            self.outcomes.append(outcome)

        monkeypatch.setattr(index_metrics, "counted", counted)

    def loop(self, **kw: Any) -> IndexLoop:
        return IndexLoop(
            Beside(self.session),  # type: ignore[arg-type]
            clock=self.clock,
            paused=kw.pop("paused", lambda: False),
            load=kw.pop("load", self._load),
            **kw,
        )

    def _load(self, settings: Settings) -> FakeEmbedder | None:
        return self.model

    async def run(self, rounds: int = 20) -> None:
        """Rounds until nothing more is due (at most `rounds`)."""
        loop = self.loop()
        for _ in range(rounds):
            if not await loop.round():
                return
        raise AssertionError("the index never ran dry")

    async def chunks(
        self, source_id: object, *, org_id: uuid.UUID | None = None
    ) -> list[SearchChunk]:
        stmt = (
            select(SearchChunk)
            .where(SearchChunk.source_id == uuid.UUID(str(source_id)))
            .order_by(SearchChunk.index_id, SearchChunk.ordinal)
            .execution_options(populate_existing=True)
        )
        return list(await self.session.scalars(stmt))

    async def generations(self, org_id: uuid.UUID) -> list[EmbeddingIndex]:
        return list(
            await self.session.scalars(
                select(EmbeddingIndex)
                .where(EmbeddingIndex.org_id == org_id)
                .order_by(EmbeddingIndex.generation)
                .execution_options(populate_existing=True)
            )
        )

    async def jobs(self, org_id: uuid.UUID) -> list[IndexJob]:
        return list(
            await self.session.scalars(
                select(IndexJob)
                .where(IndexJob.org_id == org_id)
                .execution_options(populate_existing=True)
            )
        )


@pytest.fixture
def indexing(session: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> Indexing:
    return Indexing(session, monkeypatch)


@pytest.fixture
def model_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A directory the API takes for the fixed model (manifest and files, never loaded)."""
    (tmp_path / model.MANIFEST).write_text(
        json.dumps({"model": model.REPOSITORY, "revision": model.REVISION})
    )
    for name in model.FILES:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("{}")
    monkeypatch.setattr(get_settings(), "model_dir", tmp_path)
    return tmp_path
