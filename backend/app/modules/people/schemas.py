import uuid
from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

from app.core.pagination import PageParams
from app.modules.groups.models import Group
from app.modules.users.models import User


class PeopleQuery(PageParams):
    """`q`: part of a person's name or position (never the e-mail address).
    `team_id`: only who is in that team."""

    q: str = Field(default="", max_length=100)
    team_id: uuid.UUID | None = None


class PersonTeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str


class TeamPersonOut(BaseModel):
    """A colleague as the team sees them. Deliberately no e-mail address and no role.
    `photo_tag`: the picture's tag for `/api/people/{id}/photo?tag=` (null: none).
    `teams`: the teams they are in; never a plain group."""

    id: uuid.UUID
    name: str
    position: str
    photo_tag: str | None
    teams: list[PersonTeamOut]

    @classmethod
    def of(cls, user: User, teams: Sequence[Group]) -> "TeamPersonOut":
        return cls(
            id=user.id,
            name=user.name,
            position=user.position,
            photo_tag=user.photo_tag,
            teams=[PersonTeamOut.model_validate(team) for team in teams],
        )


class PersonProfileOut(TeamPersonOut):
    """With what the person says about themselves. Of someone who left
    (`is_active` false) only the name."""

    introduction: str
    is_active: bool

    @classmethod
    def of(cls, user: User, teams: Sequence[Group]) -> "PersonProfileOut":
        if not user.is_active:
            return cls(
                id=user.id,
                name=user.name,
                position="",
                photo_tag=None,
                teams=[],
                introduction="",
                is_active=False,
            )
        return cls(
            **TeamPersonOut.of(user, teams).model_dump(),
            introduction=user.introduction,
            is_active=True,
        )
