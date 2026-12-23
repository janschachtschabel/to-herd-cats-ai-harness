"""Second review of M5 rest Task 11 after its fix wave (RC11-<n>): races on the committed
database."""

import asyncio

import pytest
from sqlalchemy import update

from app.modules.search import embedder
from app.modules.wiki.models import Page
from tests.factories import login
from tests.factories_conversion import team_page
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks
from tests.support.fake_embedder import FakeEmbedder
from tests.test_index_races import _drain, _loop


async def test_rc11_4_two_presses_of_reindex_answer_202_and_409(
    real_db: RealDb, make_real_client: MakeRealClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both wait for an open writer; the second then locks the generations its statement
    saw, not the one the first has made, and takes its number."""
    owner = await make_real_client(csrf=True)
    await login(owner, real_db.owner_email)
    page = await team_page(owner)
    await _drain(_loop(real_db, FakeEmbedder()))
    monkeypatch.setattr(embedder, "problem", lambda directory: None)
    async with real_db.database.session_factory() as writing, writing.begin():
        await writing.execute(update(Page).where(Page.id == page["id"]).values(title="Offen"))
        presses = [asyncio.ensure_future(owner.post("/api/ai/embedding-index")) for _ in range(2)]
        await waiting_for_locks(real_db, 2)
        async with asyncio.timeout(5):  # a further writer does not wait for them
            async with real_db.database.session_factory() as other, other.begin():
                other_page = await team_page(owner, "Zweite")
                await other.execute(
                    update(Page).where(Page.id == other_page["id"]).values(title="Auch")
                )
    answers = [await press for press in presses]
    assert sorted(a.status_code for a in answers) == [202, 409]
    (refused,) = [a.json()["error"]["code"] for a in answers if a.status_code == 409]
    assert refused == "embedding_index.building"
