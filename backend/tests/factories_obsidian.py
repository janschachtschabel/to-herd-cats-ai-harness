"""Obsidian connections for tests: the organisation's switch, a connection made through
the API, and `Plugin`, the calls an Obsidian plugin makes with its key alone."""

import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from httpx import AsyncClient, Response

from app.modules.spaces.models import Space
from tests.conftest import MakeClient
from tests.factories_calendar import logged_in
from tests.factories_wiki import Wiki

CONNECTIONS = "/api/obsidian/connections"
VAULT = "/api/obsidian/vault"
SETTINGS = "/api/admin/integration-settings"


async def obsidian_on(admin: AsyncClient, enabled: bool = True) -> None:
    version = (await admin.get(SETTINGS)).json()["version"]
    r = await admin.put(SETTINGS, json={"obsidian_enabled": enabled, "version": version})
    assert r.status_code == 200, r.text


async def connect(client: AsyncClient, space_id: object, **body: Any) -> dict[str, Any]:
    r = await client.post(CONNECTIONS, json={"space_id": str(space_id), "name": "Laptop", **body})
    assert r.status_code == 201, r.text
    made: dict[str, Any] = r.json()
    return made


def code_of(response: Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


@dataclass
class Plugin:
    client: AsyncClient
    key: str

    async def call(self, method: str, path: str = "", **kwargs: Any) -> Response:
        headers = {
            "Authorization": f"Bearer {self.key}",
            "X-Requested-With": "herd",
            **kwargs.pop("headers", {}),
        }
        return await self.client.request(method, VAULT + path, headers=headers, **kwargs)

    async def note(self, path: str, text: str, **known: Any) -> dict[str, Any]:
        r = await self.call("PUT", "/notes", json={"path": path, "text": text, **known})
        assert r.status_code == 200, r.text
        entry: dict[str, Any] = r.json()
        return entry

    async def file(self, path: str, content: bytes, **known: Any) -> dict[str, Any]:
        r = await self.call("PUT", "/files", params={"path": path, **known}, content=content)
        assert r.status_code == 200, r.text
        entry: dict[str, Any] = r.json()
        return entry

    async def entries(self) -> dict[str, dict[str, Any]]:
        found: list[dict[str, Any]] = []
        cursor = None
        while True:
            params = {"cursor": cursor} if cursor else {}
            page = (await self.call("GET", "/entries", params=params)).json()
            found += page["items"]
            if (cursor := page["next_cursor"]) is None:
                return {entry["path"]: entry for entry in found}


@dataclass
class Connected:
    wiki: Wiki
    space: Space
    person: AsyncClient  # signed in, the connection's owner
    connection: dict[str, Any]
    plugin: Plugin

    @property
    def id(self) -> uuid.UUID:
        return uuid.UUID(self.connection["id"])


@pytest.fixture
async def connected(
    wiki: Wiki, owner: AsyncClient, make_client: MakeClient, client: AsyncClient
) -> Connected:
    """The team space's moderator with a connection to it; `plugin` has no session."""
    await obsidian_on(owner)
    person = await logged_in(make_client, wiki.users["moderator"])
    made = await connect(person, wiki.space.id)
    return Connected(wiki, wiki.space, person, made, Plugin(client, made["secret"]))
