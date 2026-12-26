"""The no-AI lock (spec 5.4, 11): a page or a file AI must not read, whatever the
space's policy. Set and lifted with `page.moderate` in the page's space; each is a
write that names the version it read (409 otherwise). Who may not read the page gets
the same 404 as for an unknown id. What AI may read is decided in SQL
(`ai/policy_filters.py`); a file on a locked page counts as locked too.

A lock holds for the one page unless it is set `with_children`: then for every page below
it. A page made or moved below a locked one is locked with it (`service.create`, `moves`),
so knowledge kept from AI stays so as it grows; lifting is always somebody's own step.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor
from app.core.errors import Conflict, NotFound
from app.modules.audit.recorder import record
from app.modules.wiki.attachments import attachment_not_found
from app.modules.wiki.attachments_repository import AttachmentRepository
from app.modules.wiki.models import Attachment, Page
from app.modules.wiki.visibility import PageReader, check_version, page_not_found, touch


class AiLockService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.reader = PageReader(session)

    async def set_page(
        self,
        actor: Actor,
        page_id: uuid.UUID,
        no_ai: bool,
        version: int,
        *,
        with_children: bool = False,
    ) -> Page:
        if with_children:
            return await self._set_branch(actor, page_id, no_ai, version)
        page = await self.reader.readable(actor, page_id, lock=True)
        await self.reader.require_in_space(actor, Action.PAGE_MODERATE, page)
        check_version(page, version)
        if page.no_ai != no_ai:
            page.no_ai = no_ai
            touch(page, actor)
            await self.session.flush()
            await record(self.session, actor, "page.ai_lock_set", "page", page.id, {"no_ai": no_ai})
        return page

    async def _set_branch(
        self, actor: Actor, page_id: uuid.UUID, no_ai: bool, version: int
    ) -> Page:
        seen = await self.reader.readable(actor, page_id)
        await self.reader.require_in_space(actor, Action.PAGE_MODERATE, seen)
        pages = self.reader.subtree(actor)
        await pages.lock_tree(seen.space_id)
        page = await pages.live(page_id, lock=True)
        if page is None:
            raise page_not_found()
        check_version(page, version)
        await self.set_branch(actor, page, no_ai)
        await self.session.refresh(page)
        return page

    async def set_branch(self, actor: Actor, page: Page, no_ai: bool) -> None:
        """The page and every page below it; the caller checked the right and holds the
        tree lock."""
        changed = await self.reader.subtree(actor).set_ai_lock(page.space_id, page.path, no_ai)
        if changed:
            details = {"no_ai": no_ai, "pages": changed}
            await record(self.session, actor, "page.ai_lock_set", "page", page.id, details)

    async def lock_page(self, actor: Actor, page: Page) -> None:
        """The lock an editor's note asks for (`no_ai: true`, `vault/writing.py`): locking
        hides, so `page.edit` is enough; lifting stays with moderators. The caller has
        checked the right and holds the row."""
        page.no_ai = True
        touch(page, actor)
        await self.session.flush()
        await record(self.session, actor, "page.ai_lock_set", "page", page.id, {"no_ai": True})

    async def set_attachment(
        self, actor: Actor, attachment_id: uuid.UUID, no_ai: bool, version: int
    ) -> Attachment:
        repo = AttachmentRepository(self.session, self.reader.scope(actor))
        attachment = await repo.get(attachment_id, lock=True)
        if attachment is None:
            raise attachment_not_found()
        try:
            page = await self.reader.readable(actor, attachment.page_id)
        except NotFound:
            raise attachment_not_found() from None
        await self.reader.require_in_space(actor, Action.PAGE_MODERATE, page)
        if attachment.version != version:
            raise Conflict(
                code="attachment.version_conflict",
                details={"current_version": attachment.version},
            )
        if attachment.no_ai != no_ai:
            attachment.no_ai = no_ai
            attachment.version += 1
            await self.session.flush()
            details = {"page_id": str(page.id), "no_ai": no_ai}
            await record(
                self.session, actor, "attachment.ai_lock_set", "attachment", attachment.id, details
            )
        return attachment
