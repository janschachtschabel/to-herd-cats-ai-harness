"""The search's cursor (task 12 of plan M5 rest): bound to the way its list was made.

A full text list goes on from (score, id) as ever and stays full text; a combined list
also names the generation of the index it was made with. The scores of the two are no
one order, so neither goes on as the other: without a vector, or once another
generation is in use, a combined list's cursor is refused like any that cannot be used
(422 `validation_failed`) and the reader searches again.
"""

import math
import uuid
from dataclasses import dataclass

from app.core import pagination
from app.core.errors import ValidationFailed


@dataclass(frozen=True, slots=True)
class After:
    """The last hit shown; `index_id`: the generation of a combined list, else None."""

    score: float
    id: uuid.UUID
    index_id: uuid.UUID | None = None

    @property
    def key(self) -> tuple[float, uuid.UUID]:
        return (self.score, self.id)


def encode(after: After) -> str:
    if after.index_id is None:
        return pagination.encode_score_cursor(after.score, after.id)
    return pagination.encode_parts_cursor(str(after.index_id), repr(after.score), str(after.id))


def decode(cursor: str) -> After:
    try:
        return After(*pagination.decode_score_cursor(cursor))
    except ValidationFailed:
        index_id, score, id_ = pagination.decode_parts_cursor(cursor, 3)
    try:
        after = After(float(score), uuid.UUID(id_), uuid.UUID(index_id))
        if not math.isfinite(after.score):
            raise ValueError("bad score")
        return after
    except ValueError as exc:
        raise pagination.invalid_cursor(exc) from exc
