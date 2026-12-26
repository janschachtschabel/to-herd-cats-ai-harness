"""One's chats with the AI chat: listing, naming, deleting, and that they are hers."""

import uuid

from sqlalchemy import func, select, update

from app.demo.repository import DemoRepository
from app.modules.agents.models import Agent
from app.modules.agents.repository import AgentRepository
from app.modules.agents.run_models import Run, StopReason
from app.modules.ai.models import UsageRecord
from app.modules.messaging.models import Conversation
from tests.factories_assistant import CHATS, Chatting, chatting, open_chat, set_up

__all__ = ["chatting"]


async def test_a_chat_is_named_after_its_first_message(chatting: Chatting) -> None:
    await chatting.ask("Wie viele Tage Urlaub?\nUnd ab wann?", {"content": "30."})
    assert await chatting.run() == StopReason.COMPLETED
    [chat] = (await chatting.bench.people.alice.get(CHATS)).json()["items"]
    assert chat["id"] == chatting.chat and chat["title"] == "Wie viele Tage Urlaub?"


async def test_a_person_has_many_chats_newest_first_by_pages(chatting: Chatting) -> None:
    alice = chatting.bench.people.alice
    second = await open_chat(chatting.bench)
    assert second != chatting.chat
    await chatting.ask("Hallo", {"content": "Hallo."})
    await chatting.run()
    first = (await alice.get(f"{CHATS}?limit=1")).json()
    assert [c["id"] for c in first["items"]] == [chatting.chat]
    rest = (await alice.get(f"{CHATS}?limit=1&cursor={first['next_cursor']}")).json()
    assert [c["id"] for c in rest["items"]] == [second]


async def test_a_chat_is_no_direct_message_in_the_list(chatting: Chatting) -> None:
    listed = (await chatting.bench.people.alice.get("/api/dms")).json()["items"]
    assert chatting.chat not in [d["id"] for d in listed]


async def test_a_chat_is_its_person_s_alone(chatting: Chatting) -> None:
    for who in ("bob", "admin"):
        client = chatting.bench.people.clients[who]
        answers = [
            await client.patch(f"{CHATS}/{chatting.chat}", json={"title": "X", "version": 1}),
            await client.delete(f"{CHATS}/{chatting.chat}"),
        ]
        for r in answers:
            assert (r.status_code, r.json()["error"]["code"]) == (404, "assistant.chat_not_found")
        r = await client.get(f"/api/conversations/{chatting.chat}/messages")
        assert r.status_code == 404
        assert (await client.get(CHATS)).json()["items"] == []


async def test_a_dm_is_no_chat(chatting: Chatting) -> None:
    r = await chatting.bench.people.alice.delete(f"{CHATS}/{chatting.bench.dm_id}")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "assistant.chat_not_found")


async def test_naming_a_chat_at_its_version(chatting: Chatting) -> None:
    alice = chatting.bench.people.alice
    [chat] = (await alice.get(CHATS)).json()["items"]
    body = {"title": "Urlaub", "version": chat["version"]}
    r = await alice.patch(f"{CHATS}/{chatting.chat}", json=body)
    assert r.status_code == 200 and r.json()["title"] == "Urlaub"
    r = await alice.patch(f"{CHATS}/{chatting.chat}", json=body)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "assistant.chat_version_conflict")


async def test_a_name_given_while_the_first_message_is_written_stays(chatting: Chatting) -> None:
    session = chatting.bench.session
    chat = await session.get_one(Conversation, uuid.UUID(chatting.chat))
    assert chat.title is None  # as the message's request read it
    named = update(Conversation).where(Conversation.id == chat.id).values(title="Urlaub", version=2)
    await session.execute(named.execution_options(synchronize_session=False))
    await AgentRepository(session, chat.org_id).title_chat(chat, "Hallo")
    assert (chat.title, chat.version) == ("Urlaub", 2)


async def test_a_deleted_chat_is_gone_and_its_usage_stays(chatting: Chatting) -> None:
    alice, session = chatting.bench.people.alice, chatting.bench.session
    await chatting.ask("Geheim", {"content": "Antwort."})
    r = await alice.delete(f"{CHATS}/{chatting.chat}")
    assert (r.status_code, r.json()["error"]["code"]) == (409, "assistant.chat_busy")
    await chatting.run()
    used = await session.scalar(select(func.count()).select_from(UsageRecord))
    assert used
    r = await alice.delete(f"{CHATS}/{chatting.chat}")
    assert r.status_code == 204, r.text
    assert (await alice.get(f"/api/conversations/{chatting.chat}/messages")).status_code == 404
    runs = select(func.count()).select_from(Run).where(Run.conversation_id == chatting.chat)
    assert await session.scalar(runs) == 0
    assert await session.scalar(select(func.count()).select_from(UsageRecord)) == used


async def test_switched_off_the_chats_stay_readable_and_deletable(chatting: Chatting) -> None:
    alice = chatting.bench.people.alice
    await set_up(chatting.bench, enabled=False)
    assert len((await alice.get(CHATS)).json()["items"]) == 1
    said = await chatting.bench.say("Hallo?", dm=chatting.chat)
    assert said["agent_run"]["id"] is None
    assert (await alice.delete(f"{CHATS}/{chatting.chat}")).status_code == 204


async def test_the_built_in_agent_joins_no_space_and_counts_as_none_in_the_demo(
    chatting: Chatting,
) -> None:
    bench = chatting.bench
    session = bench.session
    built_in = await session.scalar(select(Agent).where(Agent.assistant))
    assert built_in is not None
    body = {"member_type": "agent", "member_id": str(built_in.id), "role": "editor"}
    space = (
        await bench.people.admin.post("/api/spaces", json={"kind": "team", "name": "T"})
    ).json()
    r = await bench.people.admin.put(f"/api/spaces/{space['id']}/members", json=body)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "agent.not_found"), r.text
    org = built_in.org_id
    others = await session.scalar(
        select(func.count()).select_from(Agent).where(Agent.org_id == org, Agent.id != built_in.id)
    )
    assert await DemoRepository(session).agents(org) == others
