"""`vault`: the team space of `wiki` as an Obsidian vault, written by its editor (or
`as_role`); `show()` is the listing by path, `text(path)` a note as the vault gets it."""

import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.wiki.vault.tree import Entry, VaultTree
from app.modules.wiki.vault.writing import VaultWriter
from tests.factories_calendar import actor_of
from tests.factories_wiki import Wiki


async def stream(data: bytes) -> AsyncIterator[bytes]:
    yield data


@dataclass
class Vault:
    session: AsyncSession
    wiki: Wiki
    actor: Actor
    space_id: uuid.UUID

    @property
    def writer(self) -> VaultWriter:
        return VaultWriter(self.session, self.actor, self.space_id, session_key="obsidian:test")

    async def as_role(self, role: str) -> "Vault":
        actor = await actor_of(self.session, self.wiki.users[role])
        return Vault(self.session, self.wiki, actor, self.space_id)

    async def tree(self) -> VaultTree:
        return await VaultTree.load(self.session, self.actor, self.space_id)

    async def show(self) -> dict[str, Entry]:
        return {entry.path: entry for entry in (await self.tree()).entries()}

    async def paths(self) -> list[str]:
        return sorted(await self.show())

    async def put(self, path: str, text: str = "") -> Entry:
        """A note as a person leaves it: a new one, or the text of the one there."""
        there = (await self.show()).get(path)
        return await self.writer.put_note(
            path, text, there and there.id, there.version if there else None
        )

    async def file(self, path: str, data: bytes) -> Entry:
        there = (await self.show()).get(path)
        return await self.writer.put_file(
            path, stream(data), there and there.id, there.version if there else None
        )

    async def move(self, old: str, new: str) -> Entry:
        there = (await self.show())[old]
        act = self.writer.move_note if there.kind == "note" else self.writer.move_file
        return await act(there.id, new, there.version)

    async def delete(self, path: str) -> None:
        there = (await self.show())[path]
        act = self.writer.delete_note if there.kind == "note" else self.writer.delete_file
        await act(there.id, there.version)

    async def text(self, path: str) -> str:
        return await (await self.tree()).note((await self.show())[path].id)


@pytest.fixture
async def vault(session: AsyncSession, wiki: Wiki) -> Vault:
    actor = await actor_of(session, wiki.users["moderator"])
    return Vault(session, wiki, actor, wiki.space.id)
