"""Who suggested a note, by name (joint review since 1.4.0, D2): the AI chat by its own
name, though nobody can address it; a personal agent to its own person alone."""

import uuid

from sqlalchemy import select, update

from app.modules.agents.models import Agent
from app.modules.boards.item_models import BoardItem
from tests.factories_assistant import Chatting, chatting
from tests.factories_boards import change, new_board, note

__all__ = ["chatting"]


async def _authors(chatting: Chatting, author: uuid.UUID) -> dict[str, str | None]:
    """The author's name as Alice, Bob and the admin read it."""
    people = chatting.bench.people
    space = (await people.admin.post("/api/spaces", json={"name": "O", "kind": "open"})).json()
    board = await new_board(people.admin, space["id"], "Ideen")
    await change(people.admin, board["id"], create=[note("Kaffee")])
    await chatting.bench.session.execute(
        update(BoardItem).values(author_type="agent", author_id=author, suggested=True)
    )
    names: dict[str, str | None] = {}
    for who in ("alice", "bob", "admin"):
        [item] = (await people.clients[who].get(f"/api/boards/{board['id']}/items")).json()["items"]
        names[who] = item["author"]["name"]
    return names


async def test_the_chat_is_named_to_everyone(chatting: Chatting) -> None:
    chat = await chatting.bench.session.scalar(select(Agent).where(Agent.assistant))
    assert chat is not None
    names = await _authors(chatting, chat.id)
    assert names == {"alice": chat.name, "bob": chat.name, "admin": chat.name}


async def test_a_personal_agent_is_named_to_its_person_alone(chatting: Chatting) -> None:
    bench = chatting.bench
    bench.agent.owner_user_id = bench.people.users["alice"].id
    await bench.session.flush()
    assert await _authors(chatting, bench.agent.id) == {
        "alice": bench.agent.name,
        "bob": None,
        "admin": None,
    }
