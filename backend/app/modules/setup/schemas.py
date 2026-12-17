"""Schemas of the setup wizard (plan Einrichtungsassistent, decision 9). The code and
the password are inputs only: no answer carries either."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.password_rule import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH
from app.modules.users.models import TIME_ZONE_MAX

CODE_MAX = 64  # 20 letters, with spaces and dashes to spare


class SetupStatusOut(BaseModel):
    """Whether the wizard is open; nothing else, ever."""

    open: bool


class SetupCodeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=CODE_MAX, repr=False)


class SetupIn(SetupCodeIn):
    """The organisation and its first owner, with her language and zone."""

    org_name: str = Field(min_length=1, max_length=120)
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(
        min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH, repr=False
    )
    locale: Literal["de", "en"] = "de"
    # An IANA name or null; one `tzdata` does not know is 422 `users.invalid_time_zone`.
    time_zone: str | None = Field(default=None, max_length=TIME_ZONE_MAX)
