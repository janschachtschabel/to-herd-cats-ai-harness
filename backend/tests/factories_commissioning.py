"""Commissioning AI members over `/mcp`: the agents' bench (Alice, her agent Ava) with
MCP and its switch for AI members on, and Alice's tokens."""

import re
from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient
from mcp.shared.exceptions import MCPError

from app.core.permissions import SpaceRole
from app.modules.spaces.models import AiPolicy, Space, SpaceKind
from tests.factories_agents import Bench
from tests.factories_external import call
from tests.factories_mcp_endpoint import Connect, text_of
from tests.factories_spaces import MakeSpace
from tests.factories_tokens import new_token
from tests.factories_wiki import new_page, publish

NOT_FOUND = "Nothing found (or not readable)."
RUN = re.compile(r"run id=([0-9a-f-]{36})")


async def switch(admin: AsyncClient, agents: bool, *, location: str = "external") -> dict[str, Any]:
    version = (await admin.get("/api/ai/mcp")).json()["version"]
    body = {"enabled": True, "data_location": location, "agents_enabled": agents}
    r = await admin.put("/api/ai/mcp", json={**body, "version": version})
    assert r.status_code == 200, r.text
    result: dict[str, Any] = r.json()
    return result


@dataclass
class Commissioning:
    bench: Bench
    connect: Connect
    make_space: MakeSpace
    token: dict[str, Any]

    async def use(
        self, tool: str, token: dict[str, Any] | None = None, **arguments: Any
    ) -> tuple[bool, str]:
        """(refused, text) of one call."""
        async with self.connect((token or self.token)["secret"]) as client:
            result = await client.call_tool(tool, arguments)
        return bool(result.is_error), text_of(result)

    async def unknown(
        self, tool: str, token: dict[str, Any] | None = None, **arguments: Any
    ) -> None:
        """There is no such tool for the token (a protocol error)."""
        async with self.connect((token or self.token)["secret"]) as client:
            with pytest.raises(MCPError, match="Unknown tool"):
                await client.call_tool(tool, arguments)

    async def offered(self, token: dict[str, Any] | None = None) -> set[str]:
        async with self.connect((token or self.token)["secret"]) as client:
            return {tool.name for tool in (await client.list_tools()).tools}

    async def ask(self, task: str, token: dict[str, Any] | None = None) -> str:
        """Ava gets the task; the run's id."""
        refused, text = await self.use(
            "ask_agent", token, agent_id=str(self.bench.agent.id), task=task
        )
        assert not refused, text
        found = RUN.search(text)
        assert found is not None, text
        return found[1]

    async def space(self, name: str, *, role: SpaceRole = SpaceRole.VIEWER) -> Space:
        """A team space Alice moderates and where Ava has `role`."""
        alice = self.bench.people.users["alice"]
        space = await self.make_space(SpaceKind.TEAM, name, [(alice, SpaceRole.MODERATOR)])
        await self.bench.join(space, role)
        return space

    async def close_to_clients(self, space: Space) -> None:
        """From now on only local models may read the space: Ava's, not the client's."""
        space.ai_policy, space.allowed_locations = AiPolicy.RESTRICTED, ["local"]
        await self.bench.session.flush()

    async def page(self, space: Space, text: str) -> dict[str, Any]:
        page = await new_page(self.bench.people.alice, space.id, "Quelle", content_md=text)
        return await publish(self.bench.people.alice, page)

    async def read_and_answer(self, page_id: object, answer: str) -> None:
        """Ava reads the page in her next run and answers."""
        replies = [call("read_page", page_id=str(page_id)), {"content": answer}]
        self.bench.stub.state.replies.extend(replies)
        await self.bench.run_next()


@pytest.fixture
async def commissioning(bench: Bench, connect: Connect, make_space: MakeSpace) -> Commissioning:
    await switch(bench.people.admin, True)
    token = await new_token(bench.people.alice, name="Claude Code", mode="write")
    return Commissioning(bench, connect, make_space, token)
