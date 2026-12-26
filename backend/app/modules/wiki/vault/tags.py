"""The tags of a note: those of its properties and those in its text, found among the tags
of the app by the name a vault can write."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.modules.tags.models import MAX_TAG_NAME_CHARS, SubjectType, Tag
from app.modules.tags.repository import tag_repository
from app.modules.tags.schemas import DEFAULT_COLOR
from app.modules.tags.service import TagService
from app.modules.wiki.models import Page
from app.modules.wiki.vault import notes


def _form(name: str) -> str:
    return notes.vault_tag(name).lower()


class NoteTags:
    """Tags of one space for its notes; the pool is read once."""

    def __init__(self, session: AsyncSession, actor: Actor, space_id: uuid.UUID) -> None:
        self.session, self.actor, self.space_id = session, actor, space_id
        self.repo = tag_repository(session, actor)
        self.service = TagService(session)
        self._pool: dict[str, Tag] | None = None
        self._makes: bool | None = None

    async def of(self, page: Page) -> list[Tag]:
        return (await self.repo.tags_for(SubjectType.PAGE, [page.id]))[page.id]

    async def wanted(self, note: notes.Note, has: list[Tag]) -> tuple[list[uuid.UUID], bool]:
        """(the tags of the note's page, whether its `tags` property names one that is not
        among them). A missing tag is made by whoever may (`page.moderate`); a tag no vault
        can write stays on the page that `has` it."""
        kept = [tag.id for tag in has if not _form(tag.name)]
        own: dict[str, list[Tag]] = {}  # two may have one form: `a b` and `a-b`
        for tag in has:
            own.setdefault(_form(tag.name), []).append(tag)
        ids, unknown = list(kept), False
        for name in note.tags:
            tags = own.get(_form(name)) or await self._find(name)
            unknown = unknown or not tags
            ids += [tag.id for tag in tags]
        for name in notes.inline_tags(note.body):
            ids += [tag.id for tag in own.get(_form(name)) or await self._find(name)]
        return list(dict.fromkeys(ids)), unknown

    async def _find(self, name: str) -> list[Tag]:
        form = _form(name)
        if not form or len(name) > MAX_TAG_NAME_CHARS:
            return []
        if self._pool is None:
            self._pool = {}
            for tag in await self.repo.all_in(self.space_id):
                self._pool.setdefault(_form(tag.name), tag)
        if form not in self._pool and await self._may_make():
            self._pool[form] = await self.service.create(
                self.actor, name, DEFAULT_COLOR, self.space_id
            )
        return [self._pool[form]] if form in self._pool else []

    async def _may_make(self) -> bool:
        if self._makes is None:
            self._makes = await can(self.session, self.actor, Action.PAGE_MODERATE, self.space_id)
        return self._makes
