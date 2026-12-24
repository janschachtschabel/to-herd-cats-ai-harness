"""The search's cursor (task 12 of plan M5 rest): bound to the way its list was made.

A full text list goes on from (score, id) as ever and stays full text. A combined list's
scores are ranks, which every text added or gone meanwhile moves, so no place in it holds
from one page to the next (review RA12-2). Its cursor names the generation of the index
it was made with and what was shown, each hit by `MARK` bytes of its id's digest: the
next page is the best of what was not shown, so nothing comes twice and nothing left is
skipped. After `MAX_SHOWN` hits the list ends (a cursor stays below 4,400 characters).

A cursor that does not read is 422 `validation_failed`; one whose list cannot go on
(no vector now, another generation in use) is 409 `search.list_expired`
(`service.py`): the reader searches again.
"""

import base64
import hashlib
import uuid
from dataclasses import dataclass

from app.core import pagination

COMBINED = "m."  # no base64: never the start of a (score, id) cursor
MARK = 4
MAX_SHOWN = 800


@dataclass(frozen=True, slots=True)
class After:
    """The last hit shown of a list by words."""

    score: float
    id: uuid.UUID

    @property
    def key(self) -> tuple[float, uuid.UUID]:
        return (self.score, self.id)


@dataclass(frozen=True, slots=True)
class Shown:
    """What was shown of a combined list, and its generation."""

    index_id: uuid.UUID
    marks: frozenset[bytes]

    def holds(self, id_: uuid.UUID) -> bool:
        return mark(id_) in self.marks


def mark(id_: uuid.UUID) -> bytes:
    return hashlib.sha256(id_.bytes).digest()[:MARK]


def encode(after: After | Shown) -> str:
    if isinstance(after, After):
        return pagination.encode_score_cursor(after.score, after.id)
    raw = after.index_id.bytes + b"".join(sorted(after.marks))
    return COMBINED + base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode(cursor: str) -> After | Shown:
    if not cursor.startswith(COMBINED):
        return After(*pagination.decode_score_cursor(cursor))
    text = cursor.removeprefix(COMBINED)
    try:
        raw = base64.b64decode(text + "=" * (-len(text) % 4), altchars=b"-_", validate=True)
    except ValueError as exc:
        raise pagination.invalid_cursor(exc) from exc
    marks = raw[16:]
    if not marks or len(marks) % MARK or len(marks) > MARK * MAX_SHOWN:
        raise pagination.invalid_cursor()
    return Shown(
        uuid.UUID(bytes=raw[:16]),
        frozenset(marks[at : at + MARK] for at in range(0, len(marks), MARK)),
    )
