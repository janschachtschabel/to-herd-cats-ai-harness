"""Whiteboards for tests: `new_board` and `change` go through the API, `note`, `frame` and
`joined` are items to create, `read_all` reads a board page by page, `everyone` is a team
space with one person per role."""

from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient
from uuid_utils.compat import uuid7

from app.modules.spaces.models import Space
from app.modules.users.models import User
from tests.conftest import MakeClient
from tests.factories import MakeUser, login
from tests.factories_spaces import MakeSpace

SETTINGS = "/api/admin/board-settings"


@dataclass(frozen=True, slots=True)
class Member:
    user: User
    client: AsyncClient


@dataclass(frozen=True, slots=True)
class Everyone:
    space: Space
    viewer: Member
    editor: Member
    second: Member  # another editor
    moderator: Member
    outsider: Member
    admin: Member  # of the organisation, in no space


@pytest.fixture
async def everyone(make_user: MakeUser, make_client: MakeClient, make_space: MakeSpace) -> Everyone:
    async def member(name: str, role: str = "member") -> Member:
        user = await make_user(email=f"{name}@example.com", name=name.title(), role=role)
        client = await make_client(csrf=True)
        await login(client, user.email)
        return Member(user, client)

    viewer, editor, second, moderator, outsider = [
        await member(name) for name in ("vera", "edda", "sven", "mona", "otto")
    ]
    admin = await member("adele", "admin")
    space = await make_space(
        "team",
        members=[
            (viewer.user, "viewer"),
            (editor.user, "editor"),
            (second.user, "editor"),
            (moderator.user, "moderator"),
        ],
    )
    return Everyone(space, viewer, editor, second, moderator, outsider, admin)


async def new_board(client: AsyncClient, space_id: object, title: str = "Ideen") -> dict[str, Any]:
    r = await client.post(f"/api/spaces/{space_id}/boards", json={"title": title})
    assert r.status_code == 201, r.text
    made: dict[str, Any] = r.json()
    return made


def note(text: str = "Idee", **fields: Any) -> dict[str, Any]:
    return {"id": str(uuid7()), "kind": "note", "text": text, **fields}


def frame(text: str = "Thema", **fields: Any) -> dict[str, Any]:
    return {"id": str(uuid7()), "kind": "frame", "text": text, "w": 600, "h": 400, **fields}


def joined(a: dict[str, Any], b: dict[str, Any], text: str = "") -> dict[str, Any]:
    ends = {"source_id": a["id"], "target_id": b["id"]}
    return {"id": str(uuid7()), "kind": "connection", "text": text, **ends}


async def change(
    client: AsyncClient, board_id: object, expect: int = 200, **changes: Any
) -> dict[str, Any]:
    r = await client.post(f"/api/boards/{board_id}/changes", json=changes)
    assert r.status_code == expect, r.text
    answer: dict[str, Any] = r.json()
    return answer


def code(answer: dict[str, Any]) -> str:
    return str(answer["error"]["code"])


async def read_all(
    client: AsyncClient, board_id: object, since: int = 0, limit: int = 100, live: bool = False
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    while True:
        params = {"since": since, "limit": limit, "live": live}
        r = await client.get(f"/api/boards/{board_id}/items", params=params)
        assert r.status_code == 200, r.text
        items += r.json()["items"]
        if not r.json()["more"]:
            return items
        since = items[-1]["revision"]
