"""A space written as an Obsidian vault into a ZIP: one note a page, every file where the
vault has it, and the marker (`marker.py`).

The tree is read once; notes and files follow in batches, each judged anew by the rights
of then and read in a transaction that ends before the store is asked. In a space whose AI
policy is `none` every note and file counts as locked."""

import asyncio
import uuid
import zipfile
from itertools import batched

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.storage import Storage
from app.modules.tags.models import SubjectType
from app.modules.tags.repository import tag_repository
from app.modules.wiki.export_files import copy_stored
from app.modules.wiki.vault import marker, names
from app.modules.wiki.vault.tree import VaultTree
from app.modules.wiki.vault.tree_repository import VaultRepository
from app.modules.wiki.visibility import PageReader

BATCH = 100


class VaultExport:
    def __init__(
        self, session: AsyncSession, actor: Actor, space_id: uuid.UUID, storage: Storage
    ) -> None:
        self.session, self.actor, self.space_id = session, actor, space_id
        self.storage = storage
        self.rows = VaultRepository(session, actor, space_id)

    async def write(self, zipped: zipfile.ZipFile) -> None:
        tree = await VaultTree.load(self.session, self.actor, self.space_id)
        about = marker.Marker(order=tree.order(), titles=tree.titles)
        notes = [id_ for id_ in tree.path if not tree.is_folder(id_)]
        for ids in batched(notes, BATCH, strict=False):
            closed = await self._closed()
            pages = await self.rows.contents(list(ids))
            tags = await tag_repository(self.session, self.actor).tags_for(
                SubjectType.PAGE, list(ids)
            )
            await self.session.commit()
            for page in pages:
                text = tree.render(page, [tag.name for tag in tags[page.id]], locked=closed)
                name = tree.path[page.id] + names.NOTE
                await asyncio.to_thread(zipped.writestr, name, text)
        for ids in batched(tree.files, BATCH, strict=False):
            closed = await self._closed()
            files = await self.rows.stored(list(ids))
            await self.session.commit()
            for id_, key, no_ai in files:
                path, home = tree.file_path[id_], tree.files[id_].page_id
                if await copy_stored(self.storage, key, path, zipped):
                    loose = home == tree.files_page and not tree.pages[home].filled
                    named = marker.LOOSE if loose else tree.path[home]
                    about.files[path] = marker.FileMark(no_ai or closed, named)
        await asyncio.to_thread(zipped.writestr, marker.PATH, about.dump())

    async def _closed(self) -> bool:
        await require(self.session, self.actor, Action.SPACE_READ, self.space_id)
        return await PageReader(self.session).repo(self.actor).closed_to_ai(self.space_id)
