import uuid

from pydantic import BaseModel, Field

from app.core.pagination import PageParams
from app.modules.users.models import User


class PeopleQuery(PageParams):
    """`q`: part of a person's name or position (never the e-mail address)."""

    q: str = Field(default="", max_length=100)


class TeamPersonOut(BaseModel):
    """A colleague as the team sees them. Deliberately no e-mail address and no role.
    `photo_tag`: the picture's tag for `/api/people/{id}/photo?tag=` (null: none)."""

    id: uuid.UUID
    name: str
    position: str
    photo_tag: str | None

    @classmethod
    def of(cls, user: User) -> "TeamPersonOut":
        return cls(id=user.id, name=user.name, position=user.position, photo_tag=user.photo_tag)


class PersonProfileOut(TeamPersonOut):
    """With what the person says about themselves. Of someone who left
    (`is_active` false) only the name."""

    introduction: str
    is_active: bool

    @classmethod
    def of(cls, user: User) -> "PersonProfileOut":
        if not user.is_active:
            return cls(
                id=user.id,
                name=user.name,
                position="",
                photo_tag=None,
                introduction="",
                is_active=False,
            )
        return cls(
            **TeamPersonOut.of(user).model_dump(), introduction=user.introduction, is_active=True
        )
