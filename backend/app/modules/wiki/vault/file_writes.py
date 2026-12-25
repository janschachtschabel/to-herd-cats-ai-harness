"""Writing files: a new one goes on the space's page for loose files until a note shows it
(`note_writes.py`); new content and a new place keep its id, so every link holds."""

import uuid
from collections.abc import AsyncIterator

from app.core.access import Action, require
from app.core.errors import Conflict
from app.modules.wiki.attachment_changes import AttachmentChanges
from app.modules.wiki.attachments import AttachmentService, attachment_not_found
from app.modules.wiki.models import Attachment
from app.modules.wiki.space_files import SpaceFiles
from app.modules.wiki.vault import names
from app.modules.wiki.vault.base import VaultWrites, clean_path, path_changed, path_taken
from app.modules.wiki.vault.tree import Entry


class FileWrites(VaultWrites):
    async def put_file(
        self,
        path: str,
        stream: AsyncIterator[bytes],
        file_id: uuid.UUID | None,
        version: int | None,
    ) -> Entry:
        """The file at `path`: a new one, or other content for one at the `version` the
        vault read. It is stored before the vault is locked: the transaction so far is
        committed, and the rights are read again."""
        path = clean_path(path, note=False)
        await require(self.session, self.actor, Action.PAGE_EDIT, self.space_id)
        files = AttachmentService(self.session)
        stored = await files.store_ahead(self.actor, names.leaf(path), stream, scan=True)
        tree = await self.open()
        there = tree.file_at(path)
        if file_id is not None:
            attachment = await self._file(file_id, version)
            if there != file_id:
                raise path_changed()
            await AttachmentChanges(self.session, self.actor).replace(attachment, stored)
        elif there is not None:
            raise path_taken()
        else:
            page = await SpaceFiles(self.session).page(self.actor, self.space_id)
            attachment = await files.add_stored(self.actor, page.id, stored, vault_path=path)
        return await self.entry(attachment.id)

    async def move_file(self, file_id: uuid.UUID, path: str, version: int) -> Entry:
        path = clean_path(path, note=False)
        tree = await self.open()
        attachment = await self._file(file_id, version)
        if tree.file_at(path) not in (None, file_id):
            raise path_taken()
        await AttachmentChanges(self.session, self.actor).rename(attachment, path)
        return await self.entry(file_id)

    async def delete_file(self, file_id: uuid.UUID, version: int) -> None:
        await self.open()
        await self._file(file_id, version)
        await AttachmentService(self.session).delete(self.actor, file_id)

    async def _file(self, file_id: uuid.UUID, version: int | None) -> Attachment:
        """The file of this vault, its row held."""
        files = AttachmentService(self.session).repo(self.actor)
        attachment = await files.get(file_id, lock=True)
        if attachment is None or attachment.space_id != self.space_id:
            raise attachment_not_found()
        await self.pages.readable(self.actor, attachment.page_id)
        if attachment.version != version:
            raise Conflict(
                code="attachment.version_conflict",
                details={"current_version": attachment.version},
            )
        return attachment
