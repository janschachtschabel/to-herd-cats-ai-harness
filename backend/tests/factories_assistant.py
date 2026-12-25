"""The AI chat's fixtures: `chatting` is `bench` with the assistant switched on (its
defaults) and a chat of Alice's; `call(name, args)` scripts one tool call of the model."""

from dataclasses import dataclass
from typing import Any

import pytest

from app.modules.agents.asks import settle_due
from app.modules.agents.run_models import StopReason
from tests.factories_agents import Bench, assign_default, bench, make_connection

__all__ = ["Chatting", "assign_default", "bench", "call", "chatting", "make_connection"]

SETTINGS = "/api/admin/assistant"
CHATS = "/api/assistant/chats"


def call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {"tool_calls": [{"name": name, "arguments": args}]}


@dataclass
class Chatting:
    bench: Bench
    chat: str

    async def set(self, **changes: Any) -> dict[str, Any]:
        return await set_up(self.bench, **changes)

    async def ask(
        self, text: str, *replies: dict[str, Any], who: str = "alice", chat: str | None = None
    ) -> dict[str, Any]:
        """Say `text` in the chat with the model's `replies` to come; the posted message."""
        self.bench.stub.state.replies.extend(replies)
        return await self.bench.say(text, who=who, dm=chat or self.chat)

    async def run(self) -> StopReason | None:
        return await self.bench.run_next()

    async def settle(self) -> int:
        async with self.bench.unit()() as session:
            return await settle_due(session)

    async def said(self, who: str = "alice", chat: str | None = None) -> list[str]:
        r = await self.bench.people.clients[who].get(
            f"/api/conversations/{chat or self.chat}/messages"
        )
        assert r.status_code == 200, r.text
        return [m["body_md"] for m in r.json()["items"]]

    def heard(self) -> str:
        """Everything the model was sent."""
        return self.bench.stub.state.texts()


async def set_up(bench: Bench, **changes: Any) -> dict[str, Any]:
    admin = bench.people.admin
    now = (await admin.get(SETTINGS)).json()
    body = {
        "enabled": True,
        "name": now["name"] or "KI-Chat",
        "instructions": now["instructions"],
        "version": now["version"],
    }
    r = await admin.put(SETTINGS, json=body | changes)
    assert r.status_code == 200, r.text
    found: dict[str, Any] = r.json()
    return found


async def open_chat(bench: Bench, who: str = "alice") -> str:
    r = await bench.people.clients[who].post(CHATS)
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


@pytest.fixture
async def chatting(bench: Bench) -> Chatting:
    await set_up(bench)
    return Chatting(bench, await open_chat(bench))
