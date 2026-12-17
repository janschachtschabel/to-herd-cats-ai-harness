"""The arguments of the tickets' writing tools (`ticket_tools.py`), as the model gives
them; checked before a tool runs."""

import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.modules.messaging.models import MAX_BODY_CHARS
from app.modules.tickets.models import (
    MAX_DESCRIPTION_CHARS,
    MAX_TITLE_CHARS,
    Priority,
    TicketKind,
)

Key = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_BODY_CHARS)
]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class CommentTicketArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: Key
    text: Text


class SetTicketStatusArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: Key
    status: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class CreateTicketArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    space_id: uuid.UUID
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TITLE_CHARS)
    ]
    description_md: Annotated[str, StringConstraints(max_length=MAX_DESCRIPTION_CHARS)] = ""
    kind: TicketKind = TicketKind.TASK
    priority: Priority = Priority.NORMAL
    parent_key: Key | None = None


class LinkTicketPageArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: Key
    page_id: uuid.UUID


class AssignTicketArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: Key
    assignee_type: Literal["user", "agent"]
    assignee_id: uuid.UUID
    reason: Reason
