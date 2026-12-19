"""`GET|POST /api/ai/embedding-index` (plan M5 rest decision 17, task 11)."""

import json
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.search import model
from tests.factories_index import Indexing
from tests.factories_wiki import Wiki, new_page

URL = "/api/ai/embedding-index"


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


async def test_without_ai_manage_it_is_not_there(wiki: Wiki) -> None:
    for client in (wiki.editor, wiki.moderator):
        for method in ("GET", "POST"):
            r = await client.request(method, URL)
            assert r.status_code == 404, r.text
            assert r.json()["error"]["code"] == "ai.not_found"


async def test_no_model_no_generation_and_no_new_one(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "model_dir", None)
    r = await wiki.admin.get(URL)
    assert r.status_code == 200, r.text
    assert r.json() == {
        "model": model.NAME,
        "model_present": False,
        "model_problem": "search.model_missing",
        "semantic": False,
        "generations": [],
    }
    r = await wiki.admin.post(URL)
    assert r.status_code == 409 and r.json()["error"]["code"] == "embedding_index.model_missing"


async def test_reindexing_builds_a_new_generation_with_progress(
    wiki: Wiki, indexing: Indexing, model_dir: Path, session: AsyncSession
) -> None:
    await new_page(wiki.editor, wiki.space_id, "Urlaub", content_md="Text")
    await indexing.run()
    first = (await wiki.admin.get(URL)).json()
    assert first["model_present"] and first["semantic"]
    assert [(g["generation"], g["state"], g["matches"]) for g in first["generations"]] == [
        (1, "ready", True)
    ]
    r = await wiki.admin.post(URL)
    assert r.status_code == 202, r.text
    building = r.json()["generations"][1]
    assert (building["generation"], building["state"], building["jobs_done"]) == (2, "building", 0)
    assert building["jobs_total"] >= 1 and r.json()["semantic"]
    again = await wiki.admin.post(URL)
    assert again.status_code == 409 and again.json()["error"]["code"] == "embedding_index.building"
    await indexing.run()
    (done,) = (await wiki.admin.get(URL)).json()["generations"]
    assert (done["generation"], done["state"], done["jobs_done"]) == (
        2,
        "ready",
        done["jobs_total"],
    )
    audit = await wiki.admin.get("/api/admin/audit", params={"action": "embedding_index.started"})
    assert audit.status_code == 200 and len(audit.json()["items"]) == 1


async def test_a_generation_of_another_model_is_named(
    wiki: Wiki, indexing: Indexing, model_dir: Path, client: AsyncClient
) -> None:
    from tests.support.fake_embedder import FakeEmbedder

    indexing.model = FakeEmbedder(name="other/model@1")
    await new_page(wiki.editor, wiki.space_id, "Urlaub")
    await indexing.run()
    body = (await wiki.admin.get(URL)).json()
    assert body["semantic"] is False
    assert [(g["model"], g["matches"]) for g in body["generations"]] == [("other/model@1", False)]
