"""Proofs of the review of M5 Task 12 (hybrid search); each fails until it is fixed."""

import threading
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models_base import utcnow
from app.modules.orgs.models import Organization
from app.modules.search import embedder, model, near
from app.modules.search.chunk_models import EmbeddingIndex, IndexState
from tests.factories_near import hybrid, indexing, model_dir, model_loaded, unit_of
from tests.factories_wiki import Wiki, new_page, publish
from tests.support.fake_embedder import FakeEmbedder

__all__ = ["hybrid", "indexing", "model_dir", "model_loaded"]
QUESTION = "wieviel urlaub steht neuen kolleginnen zu"
NEAR = "Neuen Kolleginnen steht Erholung zu."


async def _page(wiki: Wiki, title: str, content: str) -> dict[str, Any]:
    page = await new_page(wiki.editor, wiki.space_id, title, content_md=content)
    return await publish(wiki.editor, page)


async def _search(client: AsyncClient, **params: Any) -> dict[str, Any]:
    r = await client.get("/api/search", params={"q": QUESTION, "types": "page", **params})
    assert r.status_code == 200, r.text
    body: dict[str, Any] = r.json()
    return body


async def test_ra12_1_a_further_page_waits_for_a_process_that_still_loads(
    session: AsyncSession, org: Organization, model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Page two of a combined list reaches an API process that has not loaded the model
    yet (another node, a restart): it has `PAGE_WAIT` for its vector, and the model is
    there long before that, yet the page is refused (422) at once."""
    session.add(
        EmbeddingIndex(
            org_id=org.id,
            generation=1,
            model=model.NAME,
            state=IndexState.READY,
            created_at=utcnow(),
        )
    )
    await session.flush()
    monkeypatch.setattr(embedder, "_LOADED", {})

    def load(directory: Path, *, role: str) -> FakeEmbedder:
        threading.Event().wait(0.1)
        return FakeEmbedder()

    monkeypatch.setattr(embedder, "load", load)
    found = await near.prepare(unit_of(session), org.id, "Urlaub", wait=near.PAGE_WAIT)
    assert found is not None


async def test_ra12_2_a_page_added_meanwhile_repeats_no_hit(
    wiki: Wiki, session: AsyncSession, hybrid: list[str]
) -> None:
    """The full text's score is the hit's own; a rank is not: a better hit added between
    two pages moves every other one down, and the last one shown comes again."""
    for n in range(6):
        await _page(wiki, f"Seite {n}", NEAR + " Suppe" * n)
    first = await _search(wiki.viewer, limit=3)
    await _page(wiki, "Neu", QUESTION)
    second = await _search(wiki.viewer, limit=3, cursor=first["next_cursor"])
    shown = [h["id"] for h in first["items"]]
    assert not set(shown) & {h["id"] for h in second["items"]}


async def test_ra12_2_a_page_changed_meanwhile_hides_no_hit(
    wiki: Wiki, session: AsyncSession, hybrid: list[str]
) -> None:
    """And hits that go move the others up, above the cursor: some are never shown."""
    pages = [await _page(wiki, f"Seite {n}", NEAR + " Suppe" * n) for n in range(6)]
    first = await _search(wiki.viewer, limit=3)
    for gone in first["items"][:2]:
        await session.execute(
            text("UPDATE page SET content_md = 'Lampe' WHERE id = :id"), {"id": gone["id"]}
        )
    second = await _search(wiki.viewer, limit=10, cursor=first["next_cursor"])
    shown = {h["id"] for h in first["items"] + second["items"]}
    assert {p["id"] for p in pages} == shown
