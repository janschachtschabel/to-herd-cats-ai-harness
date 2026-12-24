"""The private path of the semantic index (plan M5 rest, U1, task 11): a source's text
reaches its chunks and nothing else. After indexing a page, a ticket and a file, a
change, a failing model, a lock and „Neu indexieren“, no word of them shows in a log
line, an outbox payload, a metric's labels, an audit entry or the index's answer."""

import json
import logging
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.outbox import EventOutbox
from app.modules.audit.models import AuditLog
from app.modules.search.chunk_models import SearchChunk
from tests.factories_conversion import converted, uploaded
from tests.factories_index import Indexing
from tests.factories_tickets import new_ticket
from tests.factories_wiki import Wiki, new_page
from tests.support.fake_embedder import FakeEmbedder

WORDS = ("Abfindungsgeheimnis", "Wolkenkuckucksheim", "Kuendigungsliste")
TEXT = f"{WORDS[0]} fuer {WORDS[1]}"


class Failing(FakeEmbedder):
    def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
        raise RuntimeError(" ".join(texts))  # a model whose error carries the text


def _metric_labels() -> list[str]:
    return [
        json.dumps(sample.labels)
        for family in REGISTRY.collect()
        for sample in family.samples
        if sample.name.startswith("herd_")
    ]


async def test_a_sources_text_reaches_its_chunks_and_nothing_else(
    wiki: Wiki,
    indexing: Indexing,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
    model_dir: Path,
) -> None:
    caplog.set_level(logging.DEBUG)
    page = await new_page(wiki.editor, wiki.space_id, WORDS[2], content_md=TEXT)
    await new_ticket(wiki.editor, wiki.space_id, WORDS[2], description_md=TEXT)
    file = await uploaded(wiki.editor, page, f"{WORDS[2]}.txt", b"x")
    await converted(session, file["id"], TEXT)
    indexing.model = Failing()
    await indexing.run()
    assert "index.embedding_failed" in {r.getMessage() for r in caplog.records}
    indexing.model = FakeEmbedder()
    indexing.clock.advance(timedelta(minutes=5))
    await indexing.run()
    chunks = list(await session.scalars(select(SearchChunk)))
    assert {c.source_type for c in chunks} == {"page", "ticket", "file"}
    assert all(WORDS[0] in c.text for c in chunks)

    fresh = (await wiki.editor.get(f"/api/pages/{page['id']}")).json()
    r = await wiki.moderator.put(
        f"/api/pages/{page['id']}/ai-lock", json={"no_ai": True, "version": fresh["version"]}
    )
    assert r.status_code == 200, r.text
    await indexing.run()
    answer = await wiki.admin.post("/api/ai/embedding-index")
    assert answer.status_code == 202, answer.text
    await indexing.run()
    shown = (await wiki.admin.get("/api/ai/embedding-index")).text

    texts = [json.dumps(e.payload) for e in await session.scalars(select(EventOutbox))]
    audits = [
        json.dumps(a.details)
        for a in await session.scalars(select(AuditLog))
        if not a.action.startswith(("page.", "ticket.", "attachment."))
    ]
    texts += audits + [str(r.__dict__) for r in caplog.records] + _metric_labels() + [shown]
    assert not any(word in t for t in texts for word in WORDS[:2])
