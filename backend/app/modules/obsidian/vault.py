"""One space as its connected vault reads and writes it, through the wiki's vault layer
(`wiki/vault`). `state` changes with anything in the vault: the plugin asks for it often
and lists the entries only when it moved."""

import hashlib
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, replace

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, can
from app.core.errors import Conflict
from app.core.pagination import (
    Page,
    PageParams,
    decode_parts_cursor,
    encode_parts_cursor,
    invalid_cursor,
)
from app.modules.obsidian.auth import Resolved
from app.modules.obsidian.repository import ConnectionRepository
from app.modules.wiki.attachments import AttachmentService, attachment_not_found
from app.modules.wiki.models import Attachment
from app.modules.wiki.vault.tree import Entry, VaultTree
from app.modules.wiki.vault.writing import VaultWriter
from app.modules.wiki.visibility import page_not_found

_ORDER = {"note": 0, "file": 1}


@dataclass(frozen=True, slots=True)
class EntryPage:
    page: Page[Entry]
    state: str


class ConnectedVault:
    def __init__(self, session: AsyncSession, found: Resolved) -> None:
        self.session, self.actor, self.space = session, found.actor, found.space
        # The saves of one connection fold into one version of a page for a while.
        self.writer = VaultWriter(
            session, found.actor, found.space.id, session_key=f"obsidian:{found.connection.id}"
        )

    async def state(self) -> str:
        return (await self._tree()).state()

    async def restored(self) -> uuid.UUID | None:
        return await ConnectionRepository(self.session).last_restore(self.actor.org_id)

    async def can_write(self) -> bool:
        return await can(self.session, self.actor, Action.PAGE_EDIT, self.space.id)

    async def entries(self, params: PageParams) -> EntryPage:
        """Notes first, then files, each by path. A page's `state` that differs from the
        one before says that the vault changed in between: the list begins again."""
        after = _position(params.cursor) if params.cursor else None
        tree = await self._tree()
        rest = [e for e in tree.entries() if after is None or _key(e) > after]
        items = rest[: params.limit]
        more = len(rest) > len(items)
        cursor = encode_parts_cursor(items[-1].kind, items[-1].path) if more else None
        return EntryPage(Page[Entry](items=items, next_cursor=cursor), tree.state())

    async def note(self, page_id: uuid.UUID) -> tuple[Entry, str]:
        tree = await self._tree()
        if page_id not in tree.pages:
            raise page_not_found()
        text = await tree.note(page_id)
        digest = hashlib.sha256(text.encode()).hexdigest()
        return replace(tree.entry(page_id), sha256=digest), text

    async def same(self, page_id: uuid.UUID, text: str, version: int) -> bool:
        """Whether writing `text` would leave the note as it is."""
        tree = await self._tree()
        if page_id not in tree.pages:
            raise page_not_found()
        entry = tree.entry(page_id)
        if entry.version != version:
            raise Conflict(code="page.version_conflict", details={"current_version": entry.version})
        return tree.same(page_id, text, await tree.note(page_id))

    async def file(self, file_id: uuid.UUID) -> tuple[Attachment, AsyncIterator[bytes]]:
        if file_id not in (await self._tree()).files:
            raise attachment_not_found()
        return await AttachmentService(self.session).open(self.actor, file_id)

    async def _tree(self) -> VaultTree:
        return await VaultTree.load(self.session, self.actor, self.space.id)


def _key(entry: Entry) -> tuple[int, str]:
    return _ORDER[entry.kind], entry.path


def _position(cursor: str) -> tuple[int, str]:
    kind, path = decode_parts_cursor(cursor, 2)
    if kind not in _ORDER:
        raise invalid_cursor()
    return _ORDER[kind], path
