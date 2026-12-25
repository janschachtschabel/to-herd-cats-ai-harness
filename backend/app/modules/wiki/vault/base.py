"""What every write to a vault shares: the right to write, the space's tree lock, the
vault as it is then, and its paths."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.errors import Conflict, ValidationFailed
from app.modules.wiki.models import VersionSource
from app.modules.wiki.service import PageService
from app.modules.wiki.siblings import Siblings
from app.modules.wiki.vault import names
from app.modules.wiki.vault.tags import NoteTags
from app.modules.wiki.vault.tree import Entry, VaultTree
from app.modules.wiki.vault.tree_repository import VaultRepository


def path_taken() -> Conflict:
    return Conflict(code="vault.path_taken")


def path_changed() -> Conflict:
    """The page or file lies elsewhere by now: the caller reads the vault again."""
    return Conflict(code="vault.path_changed")


def clean_path(path: str, *, note: bool) -> str:
    """The path as the vault keeps it; 422 for one that is none, or not of that kind."""
    parts = names.parts(path)
    if parts is None or names.is_note(path) != note or (note and len(parts[-1]) <= 3):
        raise ValidationFailed(code="vault.path_invalid")
    return "/".join(parts)


class VaultWrites:
    """One space written to as a vault by `actor`. Nothing is committed here (but before a
    file is stored); saves with one `session_key` fold into one version of a page."""

    def __init__(
        self, session: AsyncSession, actor: Actor, space_id: uuid.UUID, *, session_key: str
    ) -> None:
        self.session, self.actor, self.space_id = session, actor, space_id
        self.session_key = session_key
        self.pages = PageService(session)
        self.rows = VaultRepository(session, actor, space_id)
        self.tags = NoteTags(session, actor, space_id)
        self.source = VersionSource.HUMAN
        self.siblings: Siblings | None = None  # an import's, for many pages at once

    async def open(self) -> VaultTree:
        """The vault as it is, and nobody else changes its tree until the transaction ends."""
        await require(self.session, self.actor, Action.PAGE_EDIT, self.space_id)
        await self.pages.repo(self.actor).lock_tree(self.space_id)
        return await self.tree()

    async def tree(self) -> VaultTree:
        return await VaultTree.load(self.session, self.actor, self.space_id)

    async def entry(self, id_: uuid.UUID) -> Entry:
        return (await self.tree()).entry(id_)
