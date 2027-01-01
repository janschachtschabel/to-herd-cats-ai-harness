import uuid

from pydantic import BaseModel, ConfigDict


class PageWatchIn(BaseModel):
    """`with_children`: everything below the page too, also what is made there later."""

    model_config = ConfigDict(extra="forbid")

    with_children: bool = False


class WatchedAboveOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str


class PageWatchOut(BaseModel):
    """Whether one watches the page oneself; `above`: the nearest page further up that one
    watches with everything below it, so changes here are told as well."""

    model_config = ConfigDict(from_attributes=True)

    watching: bool
    with_children: bool
    above: WatchedAboveOut | None
