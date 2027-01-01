import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.modules.favorites.models import TargetKind

MAX_NAMED = 20


class QuickTargetOut(BaseModel):
    """A page or a ticket with what a link to it needs."""

    model_config = ConfigDict(from_attributes=True)

    kind: TargetKind
    id: uuid.UUID
    title: str
    number: int | None
    space_id: uuid.UUID
    space_name: str


class NamedQuery(BaseModel):
    """What a browser remembers as opened last."""

    model_config = ConfigDict(extra="forbid")

    page: list[uuid.UUID] = Field(default=[], max_length=MAX_NAMED)
    ticket: list[uuid.UUID] = Field(default=[], max_length=MAX_NAMED)
