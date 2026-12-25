"""The combined search (plan M5 rest decision 18, task 12): the best 200 of each kind by
its words, the 200 chunks of each kind nearest to the query (three a source), fused by their ranks
(`fusion.py`), and only what is shown read in full.

A chunk below a floor of likeness is left out, else every search would end in 200
"nearest" texts about something else. The floor takes the bulk of those away, not all:
a hit by meaning is near, not certainly an answer, and a search that finds nothing is
rare (review RA12-4). A list ends after at most 200 sources a kind by words and 200 by
meaning; further down it is no answer any more. A further page is the best of what was
not shown yet (`cursor.Shown`).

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
from app.modules.search.cursor import MAX_SHOWN, Shown, mark
from app.modules.search.fusion import Candidate, Found, HitType, fused
from app.modules.search.hybrid_repository import CANDIDATES, Chunk, HybridRepository
from app.modules.search.kinds import AnyHit, Kind, id_of
from app.modules.search.near import Near

# Cosine, for people and for agents. Measured with the 8-bit model (25.12.2026): answers
# p5 0.245, p50 0.417; the texts of another question p50 0.159, p95 0.297, a third of
# them above 0.2. At 0.24 4.8 % of the answers are lost and 19.1 % of the noise passes, at
# 0.3 11.4 % and 4.9 % (`scripts/embedding_eval/query_times.py` prints and judges both).
# Agents get the stricter one: every hit shown to a run counts among what it read.
MIN_SIMILARITY = 0.24
AGENT_SIMILARITY = 0.3


class Hybrid:
    def __init__(
        self,
        session: AsyncSession,
        actor: Actor,
        q: str,
        near: Near,
        *,
        floor: float = MIN_SIMILARITY,
    ) -> None:
        self.session = session
        self.q = q
        self.near = near
        self.floor = floor
        self.repository = HybridRepository(session, actor.org_id, near.index_id)

    async def page(
        self, kinds: Sequence[Kind], after: Shown | None, limit: int
    ) -> tuple[list[AnyHit], Shown | None]:
        """At most `limit` hits not shown before, and where the next page goes on."""
        order = await self.candidates(kinds)
        before = after.marks if after is not None else frozenset()
        if after is not None:
            order = [c for c in order if not after.holds(c.id)]
        shown = order[: min(limit, MAX_SHOWN - len(before))]
        marks = before | {mark(c.id) for c in shown}
        more = len(order) > len(shown) and len(marks) < MAX_SHOWN
        return await self._hits(kinds, shown), Shown(self.near.index_id, marks) if more else None

    async def candidates(self, kinds: Sequence[Kind]) -> list[Candidate]:
        words: list[Found] = []
        chunks: list[tuple[HitType, Chunk]] = []
        for kind in kinds:
            words += [Found(kind.type, *row) for row in await kind.ranks(limit=CANDIDATES)]
            if kind.seen is None:
                continue
            nearest = await self.repository.nearest(kind.type, kind.seen, self.near.vector)
            near_metrics.nearest(nearest.way)
            chunks += [(kind.type, c) for c in nearest.chunks if self._alike(c)]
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
        quotes: dict[uuid.UUID, str] = {}
        for kind in kinds:
            near = {
                c.id: c.chunk
                for c in shown
                if c.type == kind.type and c.chunk is not None and not c.by_words
            }
            if near and kind.seen is not None:
                quotes |= await self.repository.quotes(kind.type, kind.seen, self.q, near)
        hits: list[AnyHit] = []
        for c in shown:
            if (hit := found.get((c.type, c.id))) is None:  # gone since it was ranked
                continue
            hit = replace(hit, score=c.score)
            hits.append(hit if c.by_words else replace(hit, snippet=quotes.get(c.id, "")))
        return hits

    def _alike(self, chunk: Chunk) -> bool:
        return 1.0 - chunk.distance >= self.floor
