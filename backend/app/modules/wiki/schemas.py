import uuid
from datetime import datetime
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.core.principal import PrincipalType
from app.modules.wiki.models import (
    MAX_CONTENT_CHARS,
    MAX_PROPERTIES_CHARS,
    MAX_SUMMARY_CHARS,
    MAX_TITLE_CHARS,
    Page,
    PageStatus,
)
from app.modules.wiki.vault import notes

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TITLE_CHARS)
]
Markdown = Annotated[str, Field(max_length=MAX_CONTENT_CHARS)]
Summary = Annotated[str, StringConstraints(strip_whitespace=True, max_length=MAX_SUMMARY_CHARS)]


class PrincipalRef(BaseModel):
    type: PrincipalType
    id: uuid.UUID


class PropertyOut(BaseModel):
    name: str
    values: list[str]


class PageOut(BaseModel):
    """`version` guards writes (send it back; stale → 409). `collab_generation` changes
    whenever open live-editing sessions of the page end. `tags`: tag ids, by name.
    `no_ai`: locked for AI (spec 11). `reviewed_at`: the last review (publishing or
    "mark as reviewed"; null for a draft); `review_due`: the space's review interval
    has passed since (plan M7 decision 11). `properties`: the page's further properties
    as an Obsidian note has them, YAML as written; `property_list`: the same to show, null
    when they do not read as YAML. `is_template`: new pages may be made from it."""

    id: uuid.UUID
    space_id: uuid.UUID
    parent_id: uuid.UUID | None
    title: str
    slug: str
    path: str
    sort_order: int
    content_md: str
    status: PageStatus
    version: int
    collab_generation: int
    created_by: PrincipalRef
    updated_by: PrincipalRef
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None
    tags: list[uuid.UUID]
    no_ai: bool
    reviewed_at: datetime | None
    review_due: bool
    is_template: bool
    properties: str
    property_list: list[PropertyOut] | None

    @classmethod
    def of(cls, page: Page, *, tags: list[uuid.UUID], review_due: bool) -> "PageOut":
        listed = notes.listed(page.properties)
        return cls(
            id=page.id,
            space_id=page.space_id,
            parent_id=page.parent_id,
            title=page.title,
            slug=page.slug,
            path=page.path,
            sort_order=page.sort_order,
            content_md=page.content_md,
            status=page.status,
            version=page.version,
            collab_generation=page.collab_generation,
            created_by=PrincipalRef(type=page.created_by_type, id=page.created_by_id),
            updated_by=PrincipalRef(type=page.updated_by_type, id=page.updated_by_id),
            created_at=page.created_at,
            updated_at=page.updated_at,
            published_at=page.published_at,
            tags=tags,
            no_ai=page.no_ai,
            reviewed_at=page.reviewed_at,
            review_due=review_due,
            is_template=page.is_template,
            properties=page.properties,
            property_list=None
            if listed is None
            else [PropertyOut(name=name, values=values) for name, values in listed],
        )


class TreeNodeOut(BaseModel):
    """A page in the flat tree: nest by `parent_id`, order siblings by `sort_order`.
    `tags`: tag ids, by name. `review_due`: as on the page."""

    id: uuid.UUID
    parent_id: uuid.UUID | None
    title: str
    slug: str
    path: str
    status: PageStatus
    sort_order: int
    tags: list[uuid.UUID]
    review_due: bool
    is_template: bool

    @classmethod
    def of(cls, page: Page, *, tags: list[uuid.UUID], review_due: bool) -> "TreeNodeOut":
        return cls(
            id=page.id,
            parent_id=page.parent_id,
            title=page.title,
            slug=page.slug,
            path=page.path,
            status=page.status,
            sort_order=page.sort_order,
            tags=tags,
            review_due=review_due,
            is_template=page.is_template,
        )


class PageCreate(BaseModel):
    """`template_id`: a template of the space whose text and properties the page takes, in
    place of a text of its own."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    parent_id: uuid.UUID | None = None
    content_md: Markdown = ""
    template_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def _one_text(self) -> "PageCreate":
        if self.template_id is not None and self.content_md:
            raise ValueError("a template and a text of its own exclude each other")
        return self


class PageUpdate(BaseModel):
    """Fields left out stay as they are; neither may be null."""

    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    content_md: Markdown | None = None
    change_summary: Summary | None = None
    version: int

    @field_validator("title", "content_md")
    @classmethod
    def _not_null(cls, value: str | None) -> str:
        # Runs only for a field the client sent.
        if value is None:
            raise ValueError("cannot be null")
        return value


class AiLockIn(BaseModel):
    """Lock a page or a file for AI, or lift the lock; `version` as read (stale → 409)."""

    model_config = ConfigDict(extra="forbid")

    no_ai: bool
    version: int


class PageAiLockIn(AiLockIn):
    """`with_children`: every page below it too."""

    with_children: bool = False


class TemplateIn(BaseModel):
    """Whether new pages may be made from the page; `version` as read (stale → 409)."""

    model_config = ConfigDict(extra="forbid")

    is_template: bool
    version: int


class PropertiesIn(BaseModel):
    """The page's further properties, YAML as an Obsidian note has it between its `---`
    lines; kept as written even where it is no YAML. `version` as read (stale → 409)."""

    model_config = ConfigDict(extra="forbid")

    properties: Annotated[str, Field(max_length=MAX_PROPERTIES_CHARS)]
    version: int

    @field_validator("properties")
    @classmethod
    def _fits_a_note(cls, value: str) -> str:
        value = value.replace("\r\n", "\n").strip("\n")
        if "\x00" in value or notes.closes(value):
            raise ValueError("a line of three dashes or a NUL cannot stand in the properties")
        return value


class ExpectedVersion(BaseModel):
    """The page version the client read (stale → 409 `page.version_conflict`)."""

    model_config = ConfigDict(extra="forbid")

    version: int


class PageMove(BaseModel):
    """`parent_id` null: the top level. `position` among the new siblings, 0 first;
    left out: at the end, or where the page is if its parent stays."""

    model_config = ConfigDict(extra="forbid")

    parent_id: uuid.UUID | None
    position: int | None = Field(default=None, ge=0, le=1_000_000)
    version: int


class TrashedPageOut(BaseModel):
    """A page that went into the trash on its own or with the pages below it; `path`
    and `parent_id` are where it was."""

    id: uuid.UUID
    parent_id: uuid.UUID | None
    title: str
    path: str
    status: PageStatus
    trashed_at: datetime

    @classmethod
    def of(cls, page: Page) -> "TrashedPageOut":
        assert page.trashed_at is not None
        return cls(
            id=page.id,
            parent_id=page.parent_id,
            title=page.title,
            path=page.path,
            status=page.status,
            trashed_at=page.trashed_at,
        )
