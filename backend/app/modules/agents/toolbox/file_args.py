"""The arguments of the tools that make files (`file_writing.py`, spec
`2027-01-01-word-und-excel-dateien-design.md`)."""

import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt, StrictStr
from pydantic import StringConstraints as Text

from app.modules.office.document import MAX_CHARS
from app.modules.office.sheets import MAX_COLUMNS, MAX_NAME, MAX_ROWS, MAX_SHEETS

Title = Annotated[str, Text(strip_whitespace=True, min_length=1, max_length=200)]
Cell = StrictBool | StrictInt | StrictFloat | StrictStr | None
Format = Literal[
    "text", "plain", "number", "integer", "eur", "usd", "gbp", "chf", "percent", "date", "datetime"
]


class FileArgs(BaseModel):
    """What both have: the title, the file's name (the title without one) and where it
    goes (`file_target.py`)."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    file_name: Annotated[str, Text(max_length=150)] | None = None
    page_id: uuid.UUID | None = None
    space_id: uuid.UUID | None = None


class CreateDocumentArgs(FileArgs):
    content_md: Annotated[str, Text(min_length=1, max_length=MAX_CHARS)]


class ColumnArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, Text(max_length=200)]
    format: Format = "text"
    total: bool = False


class SheetArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, Text(min_length=1, max_length=MAX_NAME)]
    columns: Annotated[list[ColumnArgs], Field(min_length=1, max_length=MAX_COLUMNS)]
    rows: Annotated[list[list[Cell]], Field(max_length=MAX_ROWS)]
    total_label: Annotated[str, Text(max_length=100)] = ""


class CreateSpreadsheetArgs(FileArgs):
    sheets: Annotated[list[SheetArgs], Field(min_length=1, max_length=MAX_SHEETS)]
