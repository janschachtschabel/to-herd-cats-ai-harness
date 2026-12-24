"""What the routes of a converted file take and give (plan M5 rest, decision 8, task 4)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.models import MAX_TITLE_CHARS
from app.modules.wiki.schemas import PageOut


class AttachmentMarkdownOut(BaseModel):
    """A file's conversion with its text: `markdown` only when `state` is `done`
    (`truncated`: cut at a page's length); `error_code` only when `failed`;
    `converted_at`: when it was done or failed; `version` guards "Neu umwandeln"."""

    state: ConversionState
    error_code: str | None
    truncated: bool
    markdown: str | None
    converted_at: datetime | None
    version: int

    @classmethod
    def of(cls, row: AttachmentConversion) -> "AttachmentMarkdownOut":
        return cls(
            state=row.state,
            error_code=row.error_code,
            truncated=row.truncated,
            markdown=row.markdown if row.state == ConversionState.DONE else None,
            converted_at=row.converted_at,
            version=row.version,
        )


class ConversionRetryIn(BaseModel):
    """The conversion's `version` as read (stale → 409)."""

    model_config = ConfigDict(extra="forbid")

    version: int


class AttachmentPageIn(BaseModel):
    """`space_id`: where the page is made (`page.create` there), below `parent_id`;
    `title`: else the file's name without its extension."""

    model_config = ConfigDict(extra="forbid")

    space_id: uuid.UUID
    parent_id: uuid.UUID | None = None
    title: str | None = Field(default=None, max_length=4 * MAX_TITLE_CHARS)


class AttachmentPageOut(BaseModel):
    """`page`: the new draft; `truncated`: it holds less than the file."""

    page: PageOut
    truncated: bool
