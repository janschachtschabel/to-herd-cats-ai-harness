import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core.permissions import SpaceRole
from app.modules.groups.schemas import GroupOut
from app.modules.spaces.schemas import SpaceOut

MAX_PEOPLE = 100
TeamName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class TeamCreate(BaseModel):
    """A team with its people and its space in one step. Without `space_id` it gets a
    team space of its own name; `create_space` false: no space yet. `role`: what the
    team's people may do there."""

    model_config = ConfigDict(extra="forbid")

    name: TeamName
    description: str | None = Field(default=None, max_length=500)
    member_ids: list[uuid.UUID] = Field(default_factory=list, max_length=MAX_PEOPLE)
    create_space: bool | None = None
    space_id: uuid.UUID | None = None
    role: SpaceRole = SpaceRole.EDITOR

    @model_validator(mode="after")
    def _one_space(self) -> "TeamCreate":
        if self.create_space and self.space_id is not None:
            raise ValueError("either a new space or space_id")
        return self

    @property
    def makes_space(self) -> bool:
        return self.space_id is None and self.create_space is not False


class TeamMade(BaseModel):
    """`space`: the team's new or chosen space (null: none)."""

    team: GroupOut
    space: SpaceOut | None


class TeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
