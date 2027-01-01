"""Pages as templates (spec 2027-01-01-seitenbaum, part B): an ordinary page of the space
with a mark, from which a new page takes its text and its properties. Its files stay its
own, and neither the mark nor the tags travel with the new page."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.errors import ValidationFailed
from app.modules.wiki.models import Page
from app.modules.wiki.service import PageService
from app.modules.wiki.siblings import Siblings
from app.modules.wiki.visibility import PageReader, check_version, touch


class TemplateService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.reader = PageReader(session)

    async def mark(
        self, actor: Actor, page_id: uuid.UUID, *, is_template: bool, version: int
    ) -> Page:
        """`page.edit`; the page's text and live sessions stay."""
        page = await self.reader.readable(actor, page_id, lock=True)
        await self.reader.require_in_space(actor, Action.PAGE_EDIT, page)
        check_version(page, version)
        if is_template != page.is_template:
            page.is_template = is_template
            touch(page, actor)
            await self.session.flush()
        return page

    async def create(
        self,
        actor: Actor,
        space_id: uuid.UUID,
        parent_id: uuid.UUID | None,
        title: str,
        template_id: uuid.UUID,
    ) -> Page:
        """A new draft with the template's text and properties; locked for AI when the
        template is: read under the tree lock and held, so a lock set meanwhile is either
        seen here or comes after the new page. Only a template of this space that the
        person sees."""
        await require(self.session, actor, Action.PAGE_CREATE, space_id)
        pages, siblings = self.reader.repo(actor), Siblings()
        await siblings.lock(pages, space_id)
        template = await pages.live_in_space(space_id, template_id, hold=True)
        if (
            template is None
            or not template.is_template
            or not await self.reader.may_see(actor, template)
        ):
            raise ValidationFailed(code="page.template_not_found")
        return await PageService(self.session).create(
            actor,
            space_id,
            parent_id,
            title,
            template.content_md,
            siblings=siblings,
            properties=template.properties,
            no_ai=template.no_ai,
        )
