"""An attachment that stays itself with other content or another name (a vault's file,
`vault/file_writes.py`), so every link to it holds. The caller has checked the rights and
holds the row."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.storage_tombstones import bury
from app.modules.audit.recorder import record
from app.modules.wiki.attachments import StoredAhead, clean_filename, storage_key
from app.modules.wiki.conversions import ConversionService
from app.modules.wiki.models import Attachment


class AttachmentChanges:
    def __init__(self, session: AsyncSession, actor: Actor) -> None:
        self.session, self.actor = session, actor

    async def replace(self, attachment: Attachment, stored: StoredAhead) -> None:
        """Other content; the old file goes as a deleted attachment's."""
        if attachment.sha256 == stored.sha256:
            return
        await bury(
            self.session, self.actor.org_id, [storage_key(self.actor.org_id, attachment.sha256)]
        )
        attachment.mime, attachment.size = stored.mime, stored.size
        attachment.sha256, attachment.storage_key = stored.sha256, stored.key
        attachment.version += 1
        await self.session.flush()
        await ConversionService(self.session).renew(attachment)
        await self._audit("attachment.replaced", attachment.id, attachment.page_id)

    async def rename(self, attachment: Attachment, vault_path: str) -> None:
        """Another place and name in the vault."""
        attachment.filename = clean_filename(vault_path.rpartition("/")[2])
        attachment.vault_path = vault_path
        attachment.version += 1
        await self.session.flush()
        await self._audit("attachment.renamed", attachment.id, attachment.page_id)

    async def _audit(self, action: str, id_: uuid.UUID, page_id: uuid.UUID) -> None:
        details = {"page_id": str(page_id)}
        await record(self.session, self.actor, action, "attachment", id_, details)
