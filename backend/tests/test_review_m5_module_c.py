"""Findings of the review of the finished M5 rest, angle C (embeddings, index, hybrid
search): `.superpowers/sdd/m5/review-m5-module-c.md`."""

import uuid
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.search import indexer, model, near
from app.modules.search.chunk_models import IndexState
from tests.factories_index import Indexing, indexing, model_dir
from tests.factories_mcp_endpoint import Connect
from tests.factories_tokens import mcp_on, new_token
from tests.factories_wiki import Wiki, new_page

__all__ = ["indexing", "model_dir"]


async def test_a_rebuild_whose_model_fails_leaves_the_working_index_in_use(
    wiki: Wiki, indexing: Indexing, session: AsyncSession
) -> None:
    """MC5-1: a job dropped at its third failure counts as done, so a rebuild that
    embedded nothing turned ready and the index in use was retired and deleted."""
    pages = [
        await new_page(wiki.editor, wiki.space_id, f"Seite {i}", content_md="Urlaub")
        for i in range(3)
    ]
    await indexing.run()
    org = wiki.space.org_id
    (old,) = await indexing.generations(org)
    assert old.state == IndexState.READY

    await indexer.start(session, org, model.NAME, indexing.clock.now())
    assert indexing.model is not None
    indexing.model.fail = True  # e.g. no memory left for a batch, for four minutes
    for _ in range(4):
        await indexing.run()
        indexing.clock.advance(timedelta(minutes=2))
    indexing.model.fail = False
    await indexing.run()

    (ready,) = [g for g in await indexing.generations(org) if g.state == IndexState.READY]
    found = {
        c.source_id for p in pages for c in await indexing.chunks(p["id"]) if c.index_id == ready.id
    }
    assert found == {uuid.UUID(p["id"]) for p in pages}, "the generation in use lost its pages"


async def test_a_search_over_mcp_counts_for_its_person(
    owner: AsyncClient,
    member_client: AsyncClient,
    connect: Connect,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """MC5-2: `/mcp` names nobody, so one token's calls may take all ten places."""
    askers: list[uuid.UUID | None] = []

    async def noted(*_: Any, asker: uuid.UUID | None = None, **__: Any) -> None:
        askers.append(asker)

    monkeypatch.setattr(near, "prepare", noted)
    await mcp_on(owner)
    token = await new_token(member_client)
    async with connect(token["secret"]) as client:
        await client.call_tool("search", {"query": "wieviel urlaub"})
    me = (await member_client.get("/api/auth/me")).json()
    assert [str(a) for a in askers] == [me["user"]["id"] if "user" in me else me["id"]]


async def test_without_the_model_the_page_does_not_say_search_uses_the_index(
    wiki: Wiki, indexing: Indexing, model_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """MC5-3: "full text alone" and "uses the semantic index" on one page."""
    await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="Text")
    await indexing.run()
    monkeypatch.setattr(get_settings(), "model_dir", None)
    state = (await wiki.admin.get("/api/ai/embedding-index")).json()
    assert (state["model_present"], state["semantic"]) == (False, False)
