"""User schemas. `password_hash` is never part of any of them."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

from app.core.password_rule import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH
from app.core.plain_text import one_line, paragraphs, shows
from app.core.principal import SystemRole
from app.modules.users.models import INTRODUCTION_MAX, NAME_MAX, POSITION_MAX, TIME_ZONE_MAX


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    name: str
    system_role: SystemRole
    is_active: bool
    locale: str
    # The person's own IANA zone (null: none set; the calendar then uses UTC).
    time_zone: str | None
    last_login_at: datetime | None
    # Self-registered and waiting for an admin to approve or reject (then null).
    awaiting_approval_since: datetime | None
    version: int


class OwnUserOut(UserOut):
    """The person as `/auth/me` shows them to themselves: with how they present
    themselves to the team. `photo_tag`: the picture's tag (null: none)."""

    position: str
    introduction: str
    photo_tag: str | None


class AdminUserOut(UserOut):
    """A person as the people administration lists them: with whether TOTP is on."""

    totp_enabled: bool

    @classmethod
    def of(cls, user: object, *, totp_enabled: bool) -> "AdminUserOut":
        return cls(**UserOut.model_validate(user).model_dump(), totp_enabled=totp_enabled)


class SignupDecisionIn(BaseModel):
    """Approve or reject a waiting account: the version the client read (409)."""

    model_config = ConfigDict(extra="forbid")

    version: int


class PendingCountOut(BaseModel):
    """How many self-registered accounts wait for approval."""

    count: int


class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=120)
    password: str | None = Field(
        default=None, min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
    )
    system_role: SystemRole = SystemRole.MEMBER
    locale: str = Field(default="de", pattern=r"^(de|en)$")


class UserUpdate(BaseModel):
    """Fields left out (or null) stay as they are; any other field is refused (422)."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    system_role: SystemRole | None = None
    locale: str | None = Field(default=None, pattern=r"^(de|en)$")
    password: str | None = Field(
        default=None, min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
    )


def _fitting(text: str, most: int) -> str:
    """Cleaning can lengthen a text (NFC takes a few characters apart)."""
    if len(text) > most:
        raise ValueError("too long")
    return text


def _name(raw: str) -> str:
    if not shows(name := _fitting(one_line(raw), NAME_MAX)):
        raise ValueError("blank")
    return name


def _position(raw: str) -> str:
    return _fitting(one_line(raw), POSITION_MAX)


def _introduction(raw: str) -> str:
    return _fitting(paragraphs(raw), INTRODUCTION_MAX)


class ProfileUpdate(BaseModel):
    """What a person sets about themselves (`PATCH /api/auth/me`): a field left out
    stays as it is; `time_zone` null clears it (an IANA name otherwise, 422
    `users.invalid_time_zone`). `name`, `position` and `introduction` are how the team
    sees them: plain text, the last with line breaks; an empty text clears the last two."""

    model_config = ConfigDict(extra="forbid")

    locale: str | None = Field(default=None, pattern=r"^(de|en)$")
    time_zone: str | None = Field(default=None, max_length=TIME_ZONE_MAX)
    name: Annotated[str, AfterValidator(_name)] | None = Field(
        default=None, min_length=1, max_length=NAME_MAX
    )
    position: Annotated[str, AfterValidator(_position)] | None = Field(
        default=None, max_length=POSITION_MAX
    )
    introduction: Annotated[str, AfterValidator(_introduction)] | None = Field(
        default=None, max_length=INTRODUCTION_MAX
    )


class ProfileUpdateIn(ProfileUpdate):
    version: int


class PasswordChangeIn(BaseModel):
    """A person's own new password; the current one proves it is them."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)
    new_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)


class UserUpdateIn(UserUpdate):
    """The PATCH body: the changes plus the version the client read."""

    version: int
