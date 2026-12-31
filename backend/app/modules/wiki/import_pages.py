"""The pages an import of a ZIP makes (`transfer.py`, `okf/importing.py`): through
`PageService` and `TagService`, so every rule holds, as versions with the source `import`
that later saves of the same import fold into."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.modules.tags.models import MAX_TAG_NAME_CHARS
from app.modules.tags.repository import tag_repository
from app.modules.tags.schemas import DEFAULT_COLOR
from app.modules.tags.service import TagService
from app.modules.wiki.import_result import ImportResult
from app.modules.wiki.models import Page, PageStatus
from app.modules.wiki.models import VersionSource as Source
from app.modules.wiki.service import PageService
from app.modules.wiki.siblings import Siblings

_SESSION_SECONDS = 24 * 60 * 60  # the import's saves fold into each page's first version


class PageMaker:
    def __init__(
        self, session: AsyncSession, actor: Actor, space_id: uuid.UUID, result: ImportResult
    ) -> None:
        self.session, self.actor, self.space_id = session, actor, space_id
        self.result = result
        self.pages = PageService(session)
        self.tags = TagService(session)
        self.made: dict[str, Page] = {}  # by path
        self.locks: set[str] = set()  # paths a skipped file locks for AI (`import_page.py`)
        self.tag_ids: dict[str, uuid.UUID] = {}
        self.session_key = f"import:{uuid.uuid4().hex}"
        self.siblings = Siblings()

    async def there(self, path: str) -> Page | None:
        """The page at a path, made by this import or there before."""
        return self.made.get(path) or await self.pages.repo(self.actor).by_path(self.space_id, path)

    async def create(
        self,
        parent: Page | None,
        slug: str,
        title: str,
        body: str,
        status: object,
        no_ai: bool,
        properties: str = "",
    ) -> Page:
        path = f"{parent.path}/{slug}" if parent else slug
        no_ai = no_ai or path in self.locks
        page = await self.pages.create(
            self.actor,
            self.space_id,
            parent.id if parent else None,
            title,
            body,
            slug=slug,
            source=Source.IMPORT,
            session_key=self.session_key,
            siblings=self.siblings,
            publish=status != PageStatus.DRAFT,  # if its parent is published
            no_ai=no_ai,
            properties=properties,
        )
        self.made[page.path] = page
        self.result.created += 1
        self.result.locked += page.no_ai
        return page

    async def tag(self, page: Page, names: list[str]) -> None:
        clean = list(
            dict.fromkeys(n.strip() for n in names if 0 < len(n.strip()) <= MAX_TAG_NAME_CHARS)
        )
        missing = [n for n in clean if n.lower() not in self.tag_ids]
        found = await tag_repository(self.session, self.actor).usable_in(self.space_id, missing)
        for tag in sorted(found, key=lambda t: t.space_id is None):  # system tags win
            self.tag_ids[tag.name.lower()] = tag.id
        for name in missing:
            if name.lower() not in self.tag_ids:
                tag = await self.tags.create(self.actor, name, DEFAULT_COLOR, self.space_id)
                self.tag_ids[name.lower()] = tag.id
        ids = [self.tag_ids[n.lower()] for n in clean]
        await self.tags.set_on_new_page(self.actor, page, ids)

    async def rewrite(self, page: Page, content: str) -> None:
        if content != page.content_md:
            await self.pages.update(
                self.actor,
                page.id,
                content_md=content,
                version=page.version,
                source=Source.IMPORT,
                session_key=self.session_key,
                coalesce_seconds=_SESSION_SECONDS,
            )
