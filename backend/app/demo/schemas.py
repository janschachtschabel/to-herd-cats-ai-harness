"""The demo's load as the administration shows and takes it (plan Schlusspaket Task 3).
The people's password comes in as a `SecretStr` (never in a repr) and never goes out."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.core.password_rule import PASSWORD_MAX_LENGTH
from app.demo.api import Locale
from app.demo.models import DemoAgents

ShownState = Literal["running", "done", "failed", "interrupted", "restored"]


class DemoLoadIn(BaseModel):
    """`people_password`: the three demo people's password (the app's password rules;
    422 `demo.password_invalid` with the rule in `details.reason`). `confirm`: the
    typed word `demo.example`, needed where the installation is not fresh. `language`: the
    language of the content made; without it, that of the owner's profile."""

    model_config = ConfigDict(extra="forbid")

    people_password: SecretStr = Field(max_length=PASSWORD_MAX_LENGTH)
    confirm: str | None = Field(default=None, max_length=64)
    language: Locale | None = None


class PersonRefOut(BaseModel):
    id: uuid.UUID
    name: str


class DemoPersonOut(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    active: bool


class DemoLoadOut(BaseModel):
    """The load: `interrupted` is a `running` one whose process ended (begun more than
    60 minutes ago, or a backup was restored since it began); `restored` one whose
    backup before it was restored (a restore since it began while its row still reads
    the step `backup`: nothing of the demo is left, review RM-9). `step`: the part under
    way or where it stopped (`backup`, `people`, `pages`, `messaging`, `tickets`,
    `sprints`, `calendar`, `agents`); `archive`: the backup made before it."""

    state: ShownState
    step: str
    started_at: datetime
    finished_at: datetime | None
    error_code: str | None
    archive: str | None
    agents: DemoAgents | None
    requested_by: PersonRefOut


class DemoOut(BaseModel):
    """`fresh`: the installation holds no content of its own yet (decision 4);
    `backup_possible`: HERD_BACKUP_DIR is set; `people`: the demo people that exist."""

    enabled: Literal[True] = True
    fresh: bool
    backup_possible: bool
    load: DemoLoadOut | None
    people: list[DemoPersonOut]
