"""The AI chat as the API takes and shows it."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.modules.agents.models import AgentStatus
from app.modules.agents.schemas import Instructions, Name
from app.modules.assistant.areas import AREAS, Area, Mode
from app.modules.assistant.chats import Standing
from app.modules.assistant.setup import Setup
from app.modules.messaging.dms import DmEntry
from app.modules.messaging.models import MAX_CHAT_TITLE_CHARS, Conversation

Title = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=MAX_CHAT_TITLE_CHARS,
        pattern=r"^[^\x00-\x1f\x7f]+$",
    ),
]


class AreaOut(BaseModel):
    """`mode` null: single tools of the area were set by hand."""

    area: Area
    mode: Mode | None
    modes: list[Mode]  # what an administrator may choose here


def _areas(modes: dict[Area, Mode | None]) -> list[AreaOut]:
    return [AreaOut(area=a, mode=m, modes=list(AREAS[a].modes)) for a, m in modes.items()]


class AssistantOut(BaseModel):
    """`available`: the caller may chat now; `can_set_up`: she may switch the chat on and
    off; `has_model` false: no model is assigned to her, she reads and deletes the chats she
    has (`has_chats`), if any; `agent_id` null: nobody chatted yet, the first chat
    makes it; `areas`: what the chat can use for her now, with the
    installation's switches, her rights and what is there;
    `without_tools`: her model takes no tools, so the chat can use none of the areas."""

    available: bool
    can_set_up: bool
    has_model: bool
    has_chats: bool
    agent_id: uuid.UUID | None
    name: str | None
    areas: list[Area]
    without_tools: bool

    @classmethod
    def of(cls, found: Standing) -> "AssistantOut":
        agent = found.agent
        return cls(
            available=found.available,
            can_set_up=found.can_set_up,
            has_model=found.has_model,
            has_chats=found.has_chats,
            agent_id=agent.id if agent is not None else None,
            name=agent.name if agent is not None else None,
            areas=found.areas,
            without_tools=found.without_tools,
        )


class ChatOut(BaseModel):
    """`title` null: nothing was written there yet."""

    id: uuid.UUID
    title: str | None
    created_at: datetime
    last_message_at: datetime | None
    version: int

    @classmethod
    def of(cls, chat: Conversation, last_message_at: datetime | None = None) -> "ChatOut":
        return cls(
            id=chat.id,
            title=chat.title,
            created_at=chat.created_at,
            last_message_at=last_message_at,
            version=chat.version,
        )

    @classmethod
    def of_entry(cls, entry: DmEntry) -> "ChatOut":
        return cls.of(entry.conversation, entry.last_message_at)


class ChatRename(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title
    version: int


class AssistantSettingsOut(BaseModel):
    """`version` 0: nobody chatted or saved yet; it is on, at the areas shown."""

    agent_id: uuid.UUID | None
    enabled: bool
    name: str | None
    instructions: str
    areas: list[AreaOut]
    version: int

    @classmethod
    def of(cls, found: Setup) -> "AssistantSettingsOut":
        agent = found.agent
        return cls(
            agent_id=agent.id if agent is not None else None,
            enabled=agent is None or agent.status == AgentStatus.ACTIVE,
            name=agent.name if agent is not None else None,
            instructions=agent.instructions if agent is not None else "",
            areas=_areas(found.modes),
            version=found.version,
        )


class AssistantSettingsIn(BaseModel):
    """`areas`: the areas to set; one left out stays as it is."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool
    name: Name
    instructions: Instructions
    areas: dict[Area, Mode] = Field(default_factory=dict)
    version: int
