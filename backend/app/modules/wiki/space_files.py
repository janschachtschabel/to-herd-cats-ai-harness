"""All files of a space in one list, and the page that takes a file put there without
choosing one (Jan, 24 Dec 2026: „infos und ablagen“).

- A file belongs to a page, and is seen as its page is: the list holds the files of the
  pages the actor sees in the space (drafts only where she sees drafts, never the
  trash; `PageReader.seen`), newest first, by part of the file's name. An unseen space
  is 404 `space.not_found`; an admin outside it is audited, as on its pages.
- The page for loose files (`space_files_page`, one a space) is made when it is first
  asked for (`page.create`), published at once at the top of the tree, so everyone who
  reads the space sees its files. It is a page like any other: renamed or moved it stays
  the one; trashed or deleted, the next file makes a new one."""

import uuid
from collections.abc import Mapping
from typing import NamedTuple

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination
from app.core.access import Action, Actor, require
from app.core.pagination import PageParams, decode_id_cursor, id_page
from app.modules.users.repository import UserRepository
from app.modules.wiki.models import Attachment, Page, PageStatus
from app.modules.wiki.service import PageService
from app.modules.wiki.space_files_repository import SpaceFilesRepository
from app.modules.wiki.visibility import PageReader

TITLES: Mapping[str, str] = {"de": "Ablage", "en": "Files"}


class SpaceFile(NamedTuple):
    attachment: Attachment
    page_title: str


class SpaceFiles:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.reader = PageReader(session)
        self.files = SpaceFilesRepository(session)

    async def list(
        self, actor: Actor, space_id: uuid.UUID, q: str, params: PageParams
    ) -> pagination.Page[SpaceFile]:
        await require(self.session, actor, Action.SPACE_READ, space_id)
        before = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self.files.newest(
            self.reader.seen(actor), space_id, q.strip(), before, params.limit + 1
        )
        return id_page([SpaceFile(*row) for row in rows], params.limit, lambda f: f.attachment.id)

    async def page(self, actor: Actor, space_id: uuid.UUID) -> Page:
        """The space's page for loose files, made now if there is none."""
        await require(self.session, actor, Action.PAGE_CREATE, space_id)
        await self.reader.repo(actor).lock_tree(space_id)  # two at once make one page
        page = await self.files.live_page(actor.org_id, space_id)
        if page is not None and page.status == PageStatus.PUBLISHED:
            return page
        locale = await UserRepository(self.session).locale_of(actor.org_id, actor.principal.id)
        page = await PageService(self.session).create(
            actor, space_id, None, TITLES.get(locale, TITLES["de"]), publish=True
        )
        await self.files.set_page(actor.org_id, space_id, page.id)
        return page
