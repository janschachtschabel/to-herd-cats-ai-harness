"""Letting an agent keep a space's wiki, as the API takes and shows it."""

import uuid
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from app.modules.agents.models import AgentStatus


class CareMode(StrEnum):
    WRITE = "write"  # it changes the wiki itself
    PROPOSE = "propose"  # a person accepts each change


class Obstacle(StrEnum):
    """Why the caller cannot set it up now."""

    NOT_ALLOWED = "not_allowed"
    SPACE_CLOSED = "space_closed"  # the space's AI policy keeps it from the caller's model
    NO_TOOLS = "no_tools"  # the caller's model takes no tools


class CareIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: CareMode


class CarerOut(BaseModel):
    """`mode`: what the agent's level and the space's rule for agents let it do now.
    `manageable`: the caller may open the agent's page."""

    agent_id: uuid.UUID
    name: str
    status: AgentStatus
    mode: CareMode
    manageable: bool


class CareOut(BaseModel):
    """`obstacle`: why the caller cannot set it up (null: she can, unless an active agent
    keeps the wiki already). `personal`: it becomes the caller's own agent."""

    carer: CarerOut | None
    obstacle: Obstacle | None
    personal: bool
