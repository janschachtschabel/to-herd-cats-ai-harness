"""Reciprocal rank fusion (plan M5 rest decision 18, task 12), pure: `Σ 1/(60 + rank)`
over the two lists, the full text's hits and the nearest chunks.

Both lists are ranked over every kind at once (pages, tickets, files; messages have
words only), as the full text search has always merged them: with nothing near, the
order is exactly the full text's. A source counts with its best chunk: that chunk's
place among the nearest.
"""

import uuid
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

HitType = Literal["page", "message", "ticket", "file"]
RRF_K = 60


@dataclass(frozen=True, slots=True)
class Found:
    """A hit of the full text search, with its score there."""

    type: HitType
    id: uuid.UUID
    score: float


@dataclass(frozen=True, slots=True)
class Candidate:
    """`chunk`: the ordinal of its nearest chunk, None when only its words were found."""

    type: HitType
    id: uuid.UUID
    score: float
    by_words: bool
    chunk: int | None


def rrf(ranks: Sequence[int | None], k: int = RRF_K) -> float:
    return sum((1.0 / (k + rank) for rank in ranks if rank is not None), 0.0)


def fused(
    words: Iterable[Found], chunks: Iterable[tuple[HitType, uuid.UUID, int]]
) -> list[Candidate]:
    """Best first, then by id. `chunks`: (kind, source, ordinal), nearest first."""
    ordered = sorted(words, key=lambda f: (-f.score, f.id))
    by_words = {(f.type, f.id): rank for rank, f in enumerate(ordered, start=1)}
    near: dict[tuple[HitType, uuid.UUID], tuple[int, int]] = {}
    for rank, (kind, id_, ordinal) in enumerate(chunks, start=1):
        near.setdefault((kind, id_), (rank, ordinal))
    out = []
    for key in by_words.keys() | near.keys():
        word, chunk = by_words.get(key), near.get(key)
        score = rrf([word, None if chunk is None else chunk[0]])
        at = None if chunk is None else chunk[1]
        out.append(Candidate(key[0], key[1], score, word is not None, at))
    return sorted(out, key=lambda c: (-c.score, c.id))
