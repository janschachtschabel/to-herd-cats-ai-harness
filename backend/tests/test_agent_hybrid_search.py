"""The agents' `search` and `/mcp`'s find by meaning too (plan M5 rest decision 18, task
12): the query's vector is made before the step's transaction opens (`ToolSpec.ahead`),
the hits pass the run's read scope, the AI policy and the locks like the full text's."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import SpaceRole
from app.modules.agents.executor import Executor
from app.modules.agents.run_models import StopReason
from app.modules.ai.models import AiPolicy, DataLocation
from app.modules.search import near
from app.modules.spaces.models import SpaceKind
from app.modules.users.models import User
from tests.factories_agent_drive import tool_events
from tests.factories_agents import Bench
from tests.factories_mcp_endpoint import Connect, text_of
from tests.factories_near import hybrid, indexing, model_dir, model_loaded
from tests.factories_spaces import MakeSpace
from tests.factories_tokens import mcp_on, new_token
from tests.factories_tools import call
from tests.factories_wiki import new_page, publish
from tests.support.fake_embedder import FakeEmbedder

__all__ = ["hybrid", "indexing", "model_dir", "model_loaded"]
pytestmark = pytest.mark.usefixtures("hybrid")

QUESTION = "wieviel urlaub steht neuen kolleginnen zu"
NEAR = "Neuen Kolleginnen steht Erholung zu."
NOT_FOUND = "Nothing found (or not readable)."


async def _published(client: AsyncClient, space_id: Any, title: str) -> dict[str, Any]:
    return await publish(client, await new_page(client, space_id, title, content_md=NEAR))


async def _searched(bench: Bench, executor: Executor | None = None) -> str:
    bench.stub.state.replies.extend([call("search", query=QUESTION), {"content": "ok"}])
    await bench.say("Wie viel Urlaub?")
    assert await bench.run_next(executor) == StopReason.COMPLETED
    return str((await tool_events(bench))[-1]["text"])


async def test_a_run_finds_by_meaning_what_its_scope_and_the_policy_allow(
    bench: Bench, make_space: MakeSpace, hybrid: list[str]
) -> None:
    alice, admin = bench.people.users["alice"], bench.people.admin
    mine = [(alice, SpaceRole.EDITOR)]
    titles = ("Offen", "Fremd", "Ohne KI", "Nur EU", "Ohne Agent")
    spaces = {
        t: await make_space(SpaceKind.TEAM, f"Raum {t}", mine if t != "Fremd" else [])
        for t in titles
    }
    for title, space in spaces.items():
        await _published(admin, space.id, f"Seite {title}")
        if title != "Ohne Agent":
            await bench.join(space)
    locked = await _published(admin, spaces["Offen"].id, "Seite gesperrt")
    r = await admin.put(
        f"/api/pages/{locked['id']}/ai-lock", json={"no_ai": True, "version": locked["version"]}
    )
    assert r.status_code == 200, r.text
    spaces["Ohne KI"].ai_policy = AiPolicy.NONE
    spaces["Nur EU"].ai_policy = AiPolicy.RESTRICTED
    spaces["Nur EU"].allowed_locations = [DataLocation.EU.value]
    await bench.session.flush()
    found = await _searched(bench)
    assert hybrid == ["hybrid"]
    assert "Seite Offen" in found and "Erholung" in found
    for hidden in (*titles[1:], "gesperrt"):
        assert f"Seite {hidden}" not in found


async def test_a_runs_search_counts_for_the_person_who_asked(
    bench: Bench, monkeypatch: pytest.MonkeyPatch
) -> None:
    """MC5-2: as in the search route, so nobody's runs take every place."""
    askers: list[Any] = []

    async def noted(*_: Any, asker: Any = None, **__: Any) -> None:
        askers.append(asker)

    monkeypatch.setattr(near, "prepare", noted)
    await _searched(bench)
    assert askers == [bench.people.users["alice"].id]


async def test_a_runs_query_is_embedded_with_no_transaction_open(
    bench: Bench, model_loaded: FakeEmbedder, monkeypatch: pytest.MonkeyPatch
) -> None:
    inner, open_ = bench.unit(), [0]
    seen: list[int] = []

    @asynccontextmanager
    async def counting() -> AsyncIterator[AsyncSession]:
        async with inner() as session:
            open_[0] += 1
            try:
                yield session
            finally:
                open_[0] -= 1

    embed = model_loaded.embed

    def noted(texts: list[str], *, query: bool) -> list[list[float]]:
        if query:
            seen.append(open_[0])
        return embed(texts, query=query)

    monkeypatch.setattr(model_loaded, "embed", noted)
    await _searched(bench, Executor(counting, make_model=bench.make_model))
    assert seen == [0]


async def test_a_token_finds_by_meaning_within_its_reach(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_space: MakeSpace,
    connect: Connect,
    hybrid: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mine = [(member, SpaceRole.EDITOR)]
    spaces = {t: await make_space(SpaceKind.TEAM, t, mine) for t in ("Offen", "Zu", "Extra")}
    spaces["Fremd"] = await make_space(SpaceKind.TEAM, "Fremd")
    for title, space in spaces.items():
        await _published(owner, space.id, f"Seite {title}")
    spaces["Zu"].ai_policy = AiPolicy.NONE
    await session.flush()
    await mcp_on(owner)
    within = [str(spaces[t].id) for t in ("Offen", "Zu")]
    token = await new_token(member_client, space_ids=within)
    async with connect(token["secret"]) as client:
        found = text_of(await client.call_tool("search", {"query": QUESTION}))
        assert hybrid == ["hybrid"]

        async def none(*a: Any, **kw: Any) -> None:
            return None

        monkeypatch.setattr(near, "prepare", none)
        words = text_of(await client.call_tool("search", {"query": QUESTION}))
    assert "Seite Offen" in found
    for hidden in ("Seite Zu", "Seite Extra", "Seite Fremd"):
        assert hidden not in found
    assert words == NOT_FOUND
