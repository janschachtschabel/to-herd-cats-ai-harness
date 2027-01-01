"""Bodies and answers of the boards API. What lies on a board: `item_schemas.py`."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator

from app.core.plain_text import one_line, shows
from app.modules.boards.models import TITLE_MAX, Board
from app.modules.boards.service import BoardView
from app.modules.boards.switch import BoardSettings
from app.modules.wiki.schemas import PrincipalRef


def _title(raw: str) -> str:
    title = one_line(raw)
    if not shows(title):
        raise ValueError("shows nothing")
    return title


BoardTitle = Annotated[str, Field(max_length=TITLE_MAX), AfterValidator(_title)]


class BoardCreate(BaseModel):
    """At most 100 boards per space (409 `board.limit`)."""

    model_config = ConfigDict(extra="forbid")

    title: BoardTitle


class BoardUpdate(BaseModel):
    """Fields left out stay as they are (none can be null). `no_ai`, the lock for AI, needs
    `board.moderate`."""

    model_config = ConfigDict(extra="forbid")

    title: BoardTitle | None = None
    no_ai: bool | None = None
    version: int

    @field_validator("title", "no_ai")
    @classmethod
    def _not_null(cls, value: object) -> object:
        if value is None:  # runs only for fields the client sent
            raise ValueError("cannot be null")
        return value


class WhiteboardOut(BaseModel):
    """`revision` rises with every change of what lies on it, `version` with its own."""

    id: uuid.UUID
    space_id: uuid.UUID
    title: str
    no_ai: bool
    version: int
    revision: int
    created_by: PrincipalRef
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, board: Board) -> "WhiteboardOut":
        return cls(
            id=board.id,
            space_id=board.space_id,
            title=board.title,
            no_ai=board.no_ai,
            version=board.version,
            revision=board.revision,
            created_by=PrincipalRef(type=board.created_by_type, id=board.created_by_id),
            created_at=board.created_at,
            updated_at=board.updated_at,
        )


class BoardListed(WhiteboardOut):
    elements: int  # what lies on it, connections not counted

    @classmethod
    def seen(cls, view: BoardView) -> "BoardListed":
        return cls(**WhiteboardOut.of(view.board).model_dump(), elements=view.elements)


class BoardFound(BoardListed):
    """In the list across spaces."""

    space_name: str

    @classmethod
    def seen(cls, view: BoardView) -> "BoardFound":
        listed = BoardListed.seen(view).model_dump()
        return cls(**listed, space_name=view.space_name)


class BoardSettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool
    version: int


class BoardSettingsOut(BaseModel):
    enabled: bool
    version: int

    @classmethod
    def of(cls, settings: BoardSettings) -> "BoardSettingsOut":
        return cls(enabled=settings.enabled, version=settings.version)
