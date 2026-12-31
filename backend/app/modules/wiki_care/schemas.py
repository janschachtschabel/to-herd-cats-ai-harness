"""Letting an agent keep a space's wiki, as the API takes and shows it."""

import uuid
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class CareMode(StrEnum):
    WRITE = "write"  # it changes the wiki itself
    PROPOSE = "propose"  # a person accepts each change


class Obstacle(StrEnum):
    """Why the caller cannot set it up now."""

    NOT_ALLOWED = "not_allowed"
    NOT_MEMBER = "not_member"  # may manage it all, but reads the space by admin power alone
    SPACE_CLOSED = "space_closed"  # the space's AI policy keeps it from the caller's model
    NO_TOOLS = "no_tools"  # the caller's model takes no tools


class CareIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: CareMode


class CarerOut(BaseModel):
    """`active`: it works: the agent is active and a member of the space, and has a task
    there of a person who still acts. `mode`: what its settings and the space's rule for
    agents let it do now. `manageable`: the caller may open the agent's page. `yours`: its
    tasks are the caller's, so it reports to her."""

    agent_id: uuid.UUID
    name: str
    active: bool
    mode: CareMode
    manageable: bool
    yours: bool


class CarePageOut(BaseModel):
    id: uuid.UUID
    title: str


class CareOut(BaseModel):
    """`obstacle`: why the caller cannot set it up (null: she can, unless an active agent
    keeps the wiki already). `personal`: it becomes the caller's own agent. `sources`,
    `rules`: those pages as they stand in the space, by their titles in either language
    (null: none is called so, not yet or no longer)."""

    carer: CarerOut | None
    obstacle: Obstacle | None
    personal: bool
    sources: CarePageOut | None
    rules: CarePageOut | None
