"""Whoever has no model (any more) reads and deletes the chats she has; writing, naming and
beginning one are not possible, and the answer says why."""

from tests.factories_agents import Bench, assign_default, bench
from tests.factories_assistant import CHATS, Chatting, chatting

__all__ = ["bench", "chatting"]

STATE = "/api/assistant"


async def no_model(bench: Bench) -> None:
    await assign_default(bench.people.admin, None)


async def test_her_chats_are_listed_and_read_without_a_model(chatting: Chatting) -> None:
    alice = chatting.bench.people.alice
    await chatting.ask("Hallo", {"content": "Guten Tag."})
    await chatting.run()
    await no_model(chatting.bench)
    now = (await alice.get(STATE)).json()
    assert (now["available"], now["has_model"], now["areas"]) == (False, False, [])
    assert now["has_chats"] is True
    assert now["agent_id"] is None and now["name"] is None  # no agent is hers to know
    [chat] = (await alice.get(CHATS)).json()["items"]
    assert chat["id"] == chatting.chat
    assert sorted(await chatting.said()) == ["Guten Tag.", "Hallo"]


async def test_without_a_model_nothing_is_written_there(chatting: Chatting) -> None:
    alice = chatting.bench.people.alice
    conversation = f"/api/conversations/{chatting.chat}"
    assert (await alice.get(conversation)).json()["can_post"] is True
    await no_model(chatting.bench)
    assert (await alice.get(conversation)).json()["can_post"] is False
    r = await alice.post(f"{conversation}/messages", json={"body_md": "Hallo?"})
    assert (r.status_code, r.json()["error"]["code"]) == (403, "assistant.no_model")
    assert await chatting.said() == []
    for r in (
        await alice.post(CHATS),
        await alice.patch(f"{CHATS}/{chatting.chat}", json={"title": "X", "version": 1}),
    ):
        assert (r.status_code, r.json()["error"]["code"]) == (404, "assistant.not_found")


async def test_without_a_model_a_chat_can_be_deleted(chatting: Chatting) -> None:
    alice = chatting.bench.people.alice
    await no_model(chatting.bench)
    assert (await alice.delete(f"{CHATS}/{chatting.chat}")).status_code == 204
    r = await alice.get(CHATS)  # nothing of hers is left there
    assert (r.status_code, r.json()["error"]["code"]) == (404, "assistant.not_found")
    assert (await alice.get(STATE)).json()["has_chats"] is False


async def test_a_chat_of_another_person_stays_hidden_without_a_model(chatting: Chatting) -> None:
    await no_model(chatting.bench)
    r = await chatting.bench.people.clients["bob"].delete(f"{CHATS}/{chatting.chat}")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "assistant.not_found")


async def test_an_administrator_without_a_model_is_told_so(chatting: Chatting) -> None:
    await no_model(chatting.bench)
    now = (await chatting.bench.people.admin.get(STATE)).json()
    assert (now["available"], now["has_model"], now["can_set_up"]) == (False, False, True)
