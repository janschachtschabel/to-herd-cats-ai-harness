"""The combined search (plan M5 rest decision 18, task 12): the best 200 of each kind by
its words, the 200 chunks of each kind nearest to the query, fused by their ranks
(`fusion.py`), and only what is shown read in full.

What is not alike at all is no hit: a chunk below `MIN_SIMILARITY` is left out, else
every search would end in 200 "nearest" texts about something else and nothing would
ever be not found. So a list ends after at most 200 sources a kind by words and 200 by
meaning; further down it is no answer any more.

A hit found by its words quotes them, marked, as ever; one found by its meaning alone
quotes the chunk that was near, where most of the query's words stand, or its beginning.
"""

import uuid
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.search import near_metrics
from app.modules.search.cursor import After
from app.modules.search.fusion import Candidate, Found, HitType, fused
from app.modules.search.hybrid_repository import CANDIDATES, Chunk, HybridRepository
from app.modules.search.kinds import AnyHit, Kind, id_of
from app.modules.search.near import Near

# Cosine. An estimate between what the model gives a question with its answer and with
# another text (0.33 and 0.07 in `tests/test_embedder_model.py`); the workflow „Models“
# prints how many of the measured questions' answers lie below it.
MIN_SIMILARITY = 0.2


class Hybrid:
    def __init__(self, session: AsyncSession, actor: Actor, q: str, near: Near) -> None:
        self.session = session
        self.q = q
        self.near = near
        self.repository = HybridRepository(session, actor.org_id, near.index_id)

    async def page(
        self, kinds: Sequence[Kind], after: After | None, limit: int
    ) -> tuple[list[AnyHit], After | None]:
        """At most `limit` hits below `after`, and where the next page goes on."""
        order = await self.candidates(kinds)
        if after is not None:
            order = [c for c in order if (-c.score, c.id) > (-after.score, after.id)]
        shown = order[:limit]
        more = len(order) > limit
        last = After(shown[-1].score, shown[-1].id, self.near.index_id) if more else None
        return await self._hits(kinds, shown), last

    async def candidates(self, kinds: Sequence[Kind]) -> list[Candidate]:
        words: list[Found] = []
        chunks: list[tuple[HitType, Chunk]] = []
        for kind in kinds:
            words += [Found(kind.type, *row) for row in await kind.ranks(limit=CANDIDATES)]
            if kind.seen is None:
                continue
            nearest = await self.repository.nearest(kind.type, kind.seen, self.near.vector)
            near_metrics.nearest(nearest.way)
            chunks += [(kind.type, c) for c in nearest.chunks if alike(c)]
        chunks.sort(key=lambda found: (found[1].distance, found[1].source_id))
        return fused(words, [(kind, c.source_id, c.ordinal) for kind, c in chunks])

    async def _hits(self, kinds: Sequence[Kind], shown: list[Candidate]) -> list[AnyHit]:
        ids: dict[HitType, list[uuid.UUID]] = defaultdict(list)
        for c in shown:
            ids[c.type].append(c.id)
        found = {
            (kind.type, id_of(hit)): hit
            for kind in kinds
            if ids[kind.type]
            for hit in await kind.named(ids[kind.type])
        }
        quotes = await self.repository.quotes(
            self.q, {c.id: c.chunk for c in shown if c.chunk is not None and not c.by_words}
        )
        hits: list[AnyHit] = []
        for c in shown:
            if (hit := found.get((c.type, c.id))) is None:  # gone since it was ranked
                continue
            hit = replace(hit, score=c.score)
            hits.append(hit if c.by_words else replace(hit, snippet=quotes.get(c.id, "")))
        return hits


def alike(chunk: Chunk) -> bool:
    return 1.0 - chunk.distance >= MIN_SIMILARITY
