"""Two requests on one chat at once (real connections): two first messages, a message into
a chat that is being deleted, and the events a deleted chat leaves."""

import asyncio

import pytest
from httpx import AsyncClient
from sqlalchemy import text

import app.modules.agents.router
import app.worker.handlers  # noqa: F401 -- both register their handlers
from app.modules.assistant import chats
from app.modules.messaging import dating
from app.worker.dispatcher import Dispatcher
from tests.factories import PASSWORD, login
from tests.factories_agents import assign_default, make_connection
from tests.real_db import MakeRealClient, RealDb
from tests.support.openai_stub import OpenAIStub


async def _chat(real_db: RealDb, make: MakeRealClient, stub: OpenAIStub) -> tuple[AsyncClient, str]:
    owner = await make()
    await login(owner, real_db.owner_email, PASSWORD)
    await assign_default(owner, await make_connection(owner, stub))
    now = (await owner.get("/api/admin/assistant")).json()
    r = await owner.put(
        "/api/admin/assistant",
        json={"enabled": True, "name": "KI-Chat", "instructions": "", "version": now["version"]},
    )
    assert r.status_code == 200, r.text
    r = await owner.post("/api/assistant/chats")
    assert r.status_code == 201, r.text
    return owner, str(r.json()["id"])


async def test_two_first_messages_at_once_both_arrive(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    openai_stub: OpenAIStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner, chat = await _chat(real_db, make_real_client, openai_stub)
    both, inside = asyncio.Event(), 0
    real = dating.dated

    async def dated(*args, **kwargs):  # type: ignore[no-untyped-def]
        nonlocal inside
        found = await real(*args, **kwargs)
        inside += 1
        if inside == 2:
            both.set()
        try:  # both hold the row at once, if the lock lets them
            await asyncio.wait_for(both.wait(), 2)
        except TimeoutError:
            pass
        return found

    monkeypatch.setattr(dating, "dated", dated)
    url = f"/api/conversations/{chat}/messages"
    answers = await asyncio.gather(
        owner.post(url, json={"body_md": "eins"}), owner.post(url, json={"body_md": "zwei"})
    )
    assert [(a.status_code, a.json().get("error", {}).get("code")) for a in answers] == [
        (201, None),
        (201, None),
    ]


@pytest.mark.parametrize("round_", range(4))
async def test_two_first_messages_unsynchronised(
    round_: int, real_db: RealDb, make_real_client: MakeRealClient, openai_stub: OpenAIStub
) -> None:
    """No barrier: just two requests sent together."""
    owner, chat = await _chat(real_db, make_real_client, openai_stub)
    url = f"/api/conversations/{chat}/messages"
    answers = await asyncio.gather(
        owner.post(url, json={"body_md": "eins"}), owner.post(url, json={"body_md": "zwei"})
    )
    assert [a.status_code for a in answers] == [201, 201]


async def test_a_message_into_a_chat_deleted_meanwhile_is_not_found(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    openai_stub: OpenAIStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner, chat = await _chat(real_db, make_real_client, openai_stub)
    real = dating.dated

    async def dated(*args, **kwargs):  # type: ignore[no-untyped-def]
        r = await owner.delete(f"/api/assistant/chats/{chat}")  # the other tab, just before
        assert r.status_code == 204, r.text
        return await real(*args, **kwargs)

    monkeypatch.setattr(dating, "dated", dated)
    r = await owner.post(f"/api/conversations/{chat}/messages", json={"body_md": "hallo"})
    assert (r.status_code, r.json()["error"]["code"]) == (404, "conversation.not_found")


async def test_events_of_a_deleted_chat_are_worked_off(
    real_db: RealDb, make_real_client: MakeRealClient, openai_stub: OpenAIStub
) -> None:
    owner, chat = await _chat(real_db, make_real_client, openai_stub)
    r = await owner.post(f"/api/conversations/{chat}/messages", json={"body_md": "hallo"})
    run = r.json()["agent_run"]["id"]
    assert (await owner.post(f"/api/runs/{run}/cancel")).status_code < 300
    r = await owner.delete(f"/api/assistant/chats/{chat}")
    assert r.status_code == 204, r.text
    dispatcher = Dispatcher(real_db.database, paused=lambda: False)
    for _ in range(50):
        if not await dispatcher.dispatch_batch():
            break
    async with real_db.database.session_factory() as session:
        rows = await session.execute(text("SELECT handler, attempts FROM event_lane"))
        assert [tuple(r) for r in rows] == []


async def test_two_first_chats_at_once_make_one_assistant(
    real_db: RealDb,
    make_real_client: MakeRealClient,
    openai_stub: OpenAIStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Nobody set the chat up; both requests find no row, one of them makes it."""
    owner = await make_real_client()
    await login(owner, real_db.owner_email, PASSWORD)
    await assign_default(owner, await make_connection(owner, openai_stub))
    both, inside = asyncio.Event(), 0
    real = chats.first_use

    async def first_use(*args, **kwargs):  # type: ignore[no-untyped-def]
        nonlocal inside
        inside += 1
        if inside == 2:
            both.set()
        await asyncio.wait_for(both.wait(), 10)
        return await real(*args, **kwargs)

    monkeypatch.setattr(chats, "first_use", first_use)
    answers = await asyncio.gather(*(owner.post("/api/assistant/chats") for _ in range(2)))
    assert [a.status_code for a in answers] == [201, 201]
    settings = (await owner.get("/api/admin/assistant")).json()
    assert (settings["enabled"], settings["version"]) == (True, 1)
    assert len((await owner.get("/api/assistant/chats")).json()["items"]) == 2
