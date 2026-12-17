"""Skill library schemas (plan Schlusspaket Task 6). Titles and summaries come in
German and English; a skill's own texts stay English."""

import uuid
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.skills.format import MAX_NAME_CHARS
from app.modules.skills.library import Library
from app.modules.skills.library_adoption import Adopted, LibraryState, Shown, SkipReason

Category = Literal[
    "product",
    "support",
    "marketing",
    "sales",
    "data",
    "people",
    "operations",
    "engineering",
    "design",
    "finance",
    "legal",
    "productivity",
]


class LibraryTextOut(BaseModel):
    de: str
    en: str


class LibraryEntryOut(BaseModel):
    """`state` against the target's skills: `available` (none of the name), `adopted`
    (an active one with the library's texts), `differs` (an active one with other
    texts), `archived` (an archived one); `skill_id`/`skill_version` name that skill."""

    name: str
    category: Category
    title: LibraryTextOut
    summary: LibraryTextOut
    description: str
    state: LibraryState
    skill_id: uuid.UUID | None
    skill_version: int | None

    @classmethod
    def fields(cls, shown: Shown) -> dict[str, object]:
        entry, skill = shown.entry, shown.skill
        return {
            "name": entry.name,
            "category": entry.category,
            "title": LibraryTextOut(**entry.title),
            "summary": LibraryTextOut(**entry.summary),
            "description": entry.description,
            "state": shown.state,
            "skill_id": skill.id if skill else None,
            "skill_version": skill.version if skill else None,
        }

    @classmethod
    def of(cls, shown: Shown) -> Self:
        return cls.model_validate(cls.fields(shown))


class LibrarySourceOut(BaseModel):
    repository: str
    commit: str
    path: str
    license: str


class LibraryEntryDetailOut(LibraryEntryOut):
    """With the skill's instructions (`content`, Markdown, English) and its source."""

    content: str
    source: LibrarySourceOut

    @classmethod
    def detail(cls, shown: Shown, shelf: Library) -> Self:
        source = LibrarySourceOut(
            repository=shelf.source.repository,
            commit=shelf.source.commit,
            path=shown.entry.source_path,
            license=shelf.source.license,
        )
        return cls.model_validate(
            {**cls.fields(shown), "content": shown.entry.content, "source": source}
        )


LibraryName = Annotated[str, StringConstraints(min_length=1, max_length=MAX_NAME_CHARS)]


class LibraryAdoptIn(BaseModel):
    """`space_id`: the space to adopt into; none: organisation-wide."""

    model_config = ConfigDict(extra="forbid")

    names: Annotated[list[LibraryName], Field(min_length=1, max_length=40)]
    space_id: uuid.UUID | None = None


class LibraryAdoptedOut(BaseModel):
    name: str
    skill_id: uuid.UUID


class LibrarySkippedOut(BaseModel):
    """`reason`: exists (the target has an active skill of the name), archived (an
    archived one), unknown (no such entry in the library)."""

    name: str
    reason: SkipReason


class LibraryAdoptOut(BaseModel):
    adopted: list[LibraryAdoptedOut]
    skipped: list[LibrarySkippedOut]

    @classmethod
    def of(cls, result: Adopted) -> Self:
        return cls(
            adopted=[LibraryAdoptedOut(name=n, skill_id=i) for n, i in result.adopted],
            skipped=[LibrarySkippedOut(name=n, reason=r) for n, r in result.skipped],
        )


class LibraryRefreshIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_id: uuid.UUID
    version: int
