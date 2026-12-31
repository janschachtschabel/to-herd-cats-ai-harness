"""Skill library routes (plan Schlusspaket Task 6). Without `ai.use` or `skill.manage`
each answers 404 `skill.not_found`, as every skill route; reading and adopting need
the right to manage the target's skills (organisation-wide `skill.manage`, a space's
`page.moderate` there); a space one cannot read is 404 `space.not_found`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.pagination import Page, PageParams
from app.modules.auth.deps import ActorDep, SessionDep
from app.modules.skills.gates import SKILL_GATE
from app.modules.skills.library import Language
from app.modules.skills.library_adoption import LibraryService
from app.modules.skills.library_schemas import (
    Category,
    LibraryAdoptIn,
    LibraryAdoptOut,
    LibraryEntryDetailOut,
    LibraryEntryOut,
    LibraryRefreshIn,
)
from app.modules.skills.schemas import SkillDetailOut
from app.modules.skills.service import SkillService

skill_library = APIRouter(prefix="/skill-library", tags=["skills"], dependencies=SKILL_GATE)

SpaceQuery = Annotated[uuid.UUID | None, Query(description="the target space; none: organisation")]
LanguageQuery = Annotated[Language, Query(description="the language of a skill's own texts")]


@skill_library.get("", response_model=Page[LibraryEntryOut])
async def list_library(
    params: Annotated[PageParams, Query()],
    actor: ActorDep,
    session: SessionDep,
    space_id: SpaceQuery = None,
    category: Annotated[Category | None, Query(description="only this category")] = None,
    language: LanguageQuery = "en",
) -> Page[LibraryEntryOut]:
    """The shipped skills by name, each with its state against the target's skills."""
    page = await LibraryService(session).list(actor, space_id, category, params)
    return Page[LibraryEntryOut](
        items=[LibraryEntryOut.of(s, language) for s in page.items], next_cursor=page.next_cursor
    )


@skill_library.post("/adopt", response_model=LibraryAdoptOut)
async def adopt_from_library(
    body: LibraryAdoptIn, actor: ActorDep, session: SessionDep
) -> LibraryAdoptOut:
    """Each named skill made in the target by the caller (version 1, not assigned);
    a name the target holds is never overwritten. Each name is reported."""
    result = await LibraryService(session).adopt(actor, body.names, body.space_id, body.language)
    return LibraryAdoptOut.of(result)


@skill_library.get("/{name}", response_model=LibraryEntryDetailOut)
async def get_library_entry(
    name: str,
    actor: ActorDep,
    session: SessionDep,
    space_id: SpaceQuery = None,
    language: LanguageQuery = "en",
) -> LibraryEntryDetailOut:
    """One shipped skill with its text, source and licence; 404
    `skill_library.not_found` for a name the library lacks."""
    service = LibraryService(session)
    shown = await service.get(actor, name, space_id)
    return LibraryEntryDetailOut.detail(shown, service.shelf, language)


@skill_library.post("/{name}/refresh", response_model=SkillDetailOut)
async def refresh_from_library(
    name: str, body: LibraryRefreshIn, actor: ActorDep, session: SessionDep
) -> SkillDetailOut:
    """The skill's description and content set to the library's (a new version) at
    its `version` (409 `skill.version_conflict`); 422 `skill_library.name_mismatch`
    for a skill of another name."""
    skill = await LibraryService(session).refresh(
        actor, name, body.skill_id, body.version, body.language
    )
    skills = SkillService(session)
    return SkillDetailOut.of(skill, await skills.authors(actor, [skill]))
