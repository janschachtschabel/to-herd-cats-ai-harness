"""The skill library against a target, and adopting from it (plan Schlusspaket Task 6,
decision 12, S4).

The target is the organisation (no space) or a space; who manages its skills
(`base.require_manage`) reads the library and adopts from it, everyone else sees what
every skill route shows (`base.gate`: 404 `skill.not_found` without `ai.use`). An
entry's state against the target is read, never stored: `available` (no skill of its
name), `adopted` (an active skill of its name with the library's description and
content in one of its languages, which `Shown.language` names), `differs` (an active
one with other texts), `archived` (an archived one).

Adopting is an ordinary `SkillService.create` by the adopter, each in a savepoint; a
name the target holds is never overwritten (`exists`, `archived`), an unknown name is
skipped (`unknown`). Nothing is assigned. `refresh` is an ordinary change at the
skill's `version` that sets the library's description and content (a new version).
"""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.errors import Conflict, NotFound, ValidationFailed
from app.core.pagination import (
    Page,
    PageParams,
    decode_parts_cursor,
    encode_parts_cursor,
    invalid_cursor,
)
from app.modules.audit.recorder import record
from app.modules.skills import base, format
from app.modules.skills.library import Entry, Language, Library, library
from app.modules.skills.models import Skill, SkillState
from app.modules.skills.service import SkillChange, SkillDraft, SkillService


class LibraryState(StrEnum):
    AVAILABLE = "available"
    ADOPTED = "adopted"
    DIFFERS = "differs"
    ARCHIVED = "archived"


class SkipReason(StrEnum):
    EXISTS = "exists"
    ARCHIVED = "archived"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Shown:
    entry: Entry
    state: LibraryState
    skill: Skill | None

    @property
    def language(self) -> Language | None:
        """The language the target's skill was adopted in, while its texts are ours."""
        if self.skill is None or self.state != LibraryState.ADOPTED:
            return None
        return self.entry.language_of(self.skill.description, self.skill.content)


@dataclass
class Adopted:
    adopted: list[tuple[str, uuid.UUID]] = field(default_factory=list)
    skipped: list[tuple[str, SkipReason]] = field(default_factory=list)


def not_found() -> NotFound:
    return NotFound(code="skill_library.not_found")


def state_of(entry: Entry, skill: Skill | None) -> LibraryState:
    if skill is None:
        return LibraryState.AVAILABLE
    if skill.state == SkillState.ARCHIVED:
        return LibraryState.ARCHIVED
    same = entry.language_of(skill.description, skill.content)
    return LibraryState.ADOPTED if same else LibraryState.DIFFERS


class LibraryService:
    def __init__(self, session: AsyncSession, shelf: Library | None = None) -> None:
        self.session = session
        self.shelf = shelf or library()
        self.skills = SkillService(session)

    async def _allowed(self, actor: Actor, space_id: uuid.UUID | None) -> None:
        await base.gate(self.session, actor)
        await base.require_manage(self.session, actor, space_id)

    async def _shown(
        self, actor: Actor, space_id: uuid.UUID | None, entries: Sequence[Entry]
    ) -> list[Shown]:
        held = await base.repo(self.session, actor).of_names(space_id, [e.name for e in entries])
        by_name = {s.name: s for s in held}
        return [Shown(e, state_of(e, by_name.get(e.name)), by_name.get(e.name)) for e in entries]

    async def list(
        self,
        actor: Actor,
        space_id: uuid.UUID | None,
        category: str | None,
        params: PageParams,
    ) -> Page[Shown]:
        """By name; the cursor is the last name shown, read after the gate (review
        RW2-2: without `ai.use` a bad cursor answers like every skill route)."""
        await self._allowed(actor, space_id)
        after = None
        if params.cursor:
            after = decode_parts_cursor(params.cursor, 1)[0]
            if not format.valid_name(after):
                raise invalid_cursor()
        rows = [
            e
            for e in self.shelf.entries()
            if (category is None or e.category == category) and (after is None or e.name > after)
        ][: params.limit + 1]
        items = rows[: params.limit]
        more = len(rows) > params.limit
        cursor = encode_parts_cursor(items[-1].name) if more else None
        return Page[Shown](items=await self._shown(actor, space_id, items), next_cursor=cursor)

    async def get(self, actor: Actor, name: str, space_id: uuid.UUID | None) -> Shown:
        await self._allowed(actor, space_id)
        entry = self.shelf.get(name)
        if entry is None:
            raise not_found()
        [shown] = await self._shown(actor, space_id, [entry])
        return shown

    async def adopt(
        self,
        actor: Actor,
        names: Sequence[str],
        space_id: uuid.UUID | None,
        language: Language = "en",
    ) -> Adopted:
        await self._allowed(actor, space_id)
        wanted = list(dict.fromkeys(names))  # each once, in the order asked
        held = await base.repo(self.session, actor).of_names(space_id, wanted)
        by_name = {s.name: s for s in held}
        result = Adopted()
        for name in wanted:
            entry = self.shelf.get(name)
            if entry is None:
                result.skipped.append((name, SkipReason.UNKNOWN))
                continue
            if name in by_name:
                archived = by_name[name].state == SkillState.ARCHIVED
                reason = SkipReason.ARCHIVED if archived else SkipReason.EXISTS
                result.skipped.append((name, reason))
                continue
            text = entry.texts[language]
            draft = SkillDraft(entry.name, text.description, text.content, space_id)
            try:
                async with self.session.begin_nested():
                    skill = await self.skills.create(actor, draft)
            except Conflict:  # made meanwhile under the name
                result.skipped.append((name, SkipReason.EXISTS))
                continue
            result.adopted.append((name, skill.id))
        details = {
            "space_id": str(space_id) if space_id else None,
            "adopted": [name for name, _ in result.adopted],
            "skipped": len(result.skipped),
            "language": language,
        }
        target = ("space", space_id) if space_id else ("organization", actor.org_id)
        plain = json.loads(json.dumps(details))
        await record(self.session, actor, "skill.library_adopted", target[0], target[1], plain)
        return result

    async def refresh(
        self,
        actor: Actor,
        name: str,
        skill_id: uuid.UUID,
        version: int,
        language: Language | None = None,
    ) -> Skill:
        """The skill set to the library's texts in `language`, without one in the language
        it holds, else in English (a new version, audited `skill.updated`)."""
        await base.gate(self.session, actor)
        entry = self.shelf.get(name)
        if entry is None:
            raise not_found()
        skill = await self.skills.managed(actor, skill_id, version)
        if skill.name != entry.name:
            raise ValidationFailed(code="skill_library.name_mismatch")
        held = entry.language_of(skill.description, skill.content)
        text = entry.texts[language or held or "en"]
        change = SkillChange(version, description=text.description, content=text.content)
        return await self.skills.update(actor, skill_id, change)
