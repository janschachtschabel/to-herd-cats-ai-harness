import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.principal import PrincipalType
from app.modules.groups.repository import NamedGroupMember


class GroupOut(BaseModel):
    """`is_team`: a team of the organisation, which spaces can belong to."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    is_team: bool
    version: int


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    is_team: bool = False


class GroupUpdate(BaseModel):
    """Fields left out stay as they are; an explicit null clears the description. Without
    `is_team` its spaces belong to no team any more, and it stays a member of them. Any
    other field is refused (422)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    is_team: bool | None = None

    @field_validator("name", "is_team")
    @classmethod
    def _not_cleared[T](cls, value: T | None) -> T:
        # Runs only for a value the client sent: null is not a name.
        if value is None:
            raise ValueError("cannot be null")
        return value


class GroupUpdateIn(GroupUpdate):
    version: int


class GroupMemberIn(BaseModel):
    """People only in M1; agents join in M6."""

    member_type: Literal[PrincipalType.USER]
    member_id: uuid.UUID


class GroupMemberOut(BaseModel):
    """`name`: the person's display name."""

    member_type: PrincipalType
    member_id: uuid.UUID
    name: str

    @classmethod
    def of(cls, row: NamedGroupMember) -> "GroupMemberOut":
        return cls(
            member_type=row.member.member_type, member_id=row.member.member_id, name=row.name
        )
