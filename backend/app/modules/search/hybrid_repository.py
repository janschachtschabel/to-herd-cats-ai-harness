"""The SQL of the nearest chunks (plan M5 rest decision 18, invariant U2, task 12).

`seen` is a kind's own statement of what the actor may find (`kinds.Kind.seen`: ids and
the versions of their texts); rights, tags, drafts, trash, locks and AI policy stand in
it alone, and both ways below hold it inside the one statement that ranks. A chunk
counts only in the generation asked for and at the version its source's text has now.

At most `PER_SOURCE` chunks of one source are ranked (review MC5-4): a text of 200,000
characters makes some 110 chunks, and two handbooks would take every place there is.

Two ways, chosen by how many chunks there are to see (counted up to `EXACT_MAX`):

- **exact**, up to 10,000: the sources first, then the distance to every chunk of
  theirs. Computing them all first (`MATERIALIZED`) keeps the planner off the HNSW index,
  which knows nothing of rights: it would look at its own nearest and drop what may not
  be seen, giving a person who sees little of the organisation next to nothing. It also
  keeps the vectors out of the sorting by source, which took twice the time with them.
- **HNSW**, beyond: the index in the order of distance, the rights as `EXISTS` on what
  it yields, `hnsw.ef_search` at its most (1,000) and from pgvector 0.8 on scanning on
  until enough passed (`hnsw.iterative_scan`). Fewer than `WANTED` even so, counted once
  no source has more than its share (audit AU1-2: a few long texts can fill it): the exact
  way, slower and complete, up to `EXACT_LIMIT` chunks to see; beyond, what the index
  gave (review RA12-7: the distance to every one of them would have no bound; before 0.8
  whoever sees a small part of a very large stock always gets here). The planner would
  not take the index by itself: it guesses a few hundred chunks behind the rights
  whatever there are, and sorts them all. So sorting is off for this one statement, and
  `OFFSET 0` keeps the rights a lookup per chunk (never a join over everything seen).

The query's vector is bound once, as an uncorrelated subquery the plan runs once: a
parameter's text would be parsed anew for each row compared.
"""

import uuid
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy import (
    CTE,
    ColumnElement,
    Float,
    Select,
    Text,
    and_,
    cast,
    func,
    literal,
    select,
    text,
    tuple_,
)
from sqlalchemy.dialects.postgresql import REGCONFIG, TSQUERY
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.vector_extension import SCHEMA
from app.modules.search import model
from app.modules.search.chunk_models import SearchChunk
from app.modules.search.fusion import HitType
from app.modules.search.repository import START, STOP
from app.modules.search.vector_type import Vector

CANDIDATES = 200
PER_SOURCE = 3
WANTED = CANDIDATES
EXACT_MAX = 10_000
EXACT_LIMIT = 50_000  # what the exact way may compute where the index gave too few
EF_SEARCH = 1000  # the most pgvector allows
MAX_SCAN_TUPLES = 40_000
# Off while the index leads: sorting everything instead, and compiling the statement
# for its high (mis)estimate, which would take longer than the search.
PLANNER = ("enable_sort", "jit")

GERMAN = cast(literal("german"), REGCONFIG)
_QUOTE = (
    f"StartSel={START}, StopSel={STOP}, MaxWords=35, MinWords=20, "
    'MaxFragments=1, FragmentDelimiter=" … "'
)

Seen = Select[uuid.UUID, int]


@dataclass(frozen=True, slots=True)
class Chunk:
    source_id: uuid.UUID
    ordinal: int
    distance: float  # cosine


@dataclass(frozen=True, slots=True)
class Nearest:
    chunks: list[Chunk]  # nearest first
    way: str  # `near_metrics.PATHS`


def spread(found: Iterable[Chunk]) -> list[Chunk]:
    """Of chunks, nearest first: the `CANDIDATES` first, at most `PER_SOURCE` a source."""
    places: Counter[uuid.UUID] = Counter()
    kept = []
    for chunk in found:
        places[chunk.source_id] += 1
        if places[chunk.source_id] <= PER_SOURCE:
            kept.append(chunk)
    return kept[:CANDIDATES]


def of_index(index_id: uuid.UUID) -> ColumnElement[bool]:
    return SearchChunk.index_id == index_id


def current(version: ColumnElement[int]) -> ColumnElement[bool]:
    return SearchChunk.source_version == version


def _distance(vector: list[float]) -> ColumnElement[float]:
    once = select(literal(vector, Vector(model.DIMENSION))).scalar_subquery()
    return SearchChunk.embedding.op(f"OPERATOR({SCHEMA}.<=>)", return_type=Float())(once)


def _any_word(q: str) -> ColumnElement[object]:
    """The query's words, any of them (the full text wants all)."""
    every = cast(func.plainto_tsquery(GERMAN, q), Text)
    return cast(func.replace(every, " & ", " | "), TSQUERY)


_versions: dict[str, tuple[int, ...]] = {}


class HybridRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID, index_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id
        self.index_id = index_id

    async def nearest(self, kind: HitType, seen: Seen, vector: list[float]) -> Nearest:
        """The `CANDIDATES` chunks of the kind nearest to `vector` among what is seen."""
        if await self.visible(kind, seen, EXACT_MAX) <= EXACT_MAX:
            return Nearest(await self._rows(self.exact(kind, seen, vector)), "exact")
        found = spread(await self._led_by_index(kind, seen, vector))
        if len(found) >= WANTED:
            return Nearest(found, "hnsw")
        if await self.visible(kind, seen, EXACT_LIMIT) > EXACT_LIMIT:
            return Nearest(found, "hnsw_short")
        return Nearest(await self._rows(self.exact(kind, seen, vector)), "hnsw_exact")

    async def _led_by_index(self, kind: HitType, seen: Seen, vector: list[float]) -> list[Chunk]:
        before = (await self.session.execute(select(*map(func.current_setting, PLANNER)))).one()
        await self._tune()
        found = await self._rows(self.by_index(kind, seen, vector))
        await self.session.execute(
            select(
                *(
                    func.set_config(name, old, True)
                    for name, old in zip(PLANNER, before, strict=True)
                )
            )
        )
        # a relaxed scan is nearly in order
        return sorted(found, key=lambda chunk: (chunk.distance, chunk.source_id, chunk.ordinal))

    async def visible(self, kind: HitType, seen: Seen, most: int) -> int:
        """The chunks there are to see, counted to one beyond `most`."""
        some = self._joined(kind, seen.cte("seen")).limit(most + 1).subquery()
        return await self.session.scalar(select(func.count()).select_from(some)) or 0

    def _of(self, kind: HitType) -> ColumnElement[bool]:
        return and_(
            SearchChunk.org_id == self.org_id,
            of_index(self.index_id),
            SearchChunk.source_type == kind,
        )

    def _joined(self, kind: HitType, sources: CTE) -> Select[uuid.UUID, int]:
        on = and_(SearchChunk.source_id == sources.c.id, current(sources.c.version))
        return (
            select(SearchChunk.source_id, SearchChunk.ordinal)
            .join(sources, on)
            .where(self._of(kind))
        )

    def exact(
        self, kind: HitType, seen: Seen, vector: list[float]
    ) -> Select[uuid.UUID, int, float]:
        sources = seen.cte("seen").prefix_with("MATERIALIZED")
        distance = _distance(vector).label("distance")
        every = self._joined(kind, sources).add_columns(distance)
        far = every.cte("far").prefix_with("MATERIALIZED").c
        nth = func.row_number().over(partition_by=far.source_id, order_by=far.distance)
        found = select(*far, nth.label("nth")).subquery("ranked").c
        return (
            select(found.source_id, found.ordinal, found.distance)
            .where(found.nth <= PER_SOURCE)
            .order_by(found.distance, found.source_id, found.ordinal)
            .limit(CANDIDATES)
        )

    def by_index(
        self, kind: HitType, seen: Seen, vector: list[float]
    ) -> Select[uuid.UUID, int, float]:
        source, version = seen.selected_columns
        may = (
            seen.where(source == SearchChunk.source_id, current(version))
            .correlate(SearchChunk)
            .offset(0)
            .exists()
        )
        distance = _distance(vector)
        return (
            select(SearchChunk.source_id, SearchChunk.ordinal, distance.label("distance"))
            .where(self._of(kind), may)
            .order_by(distance)
            .limit(CANDIDATES * PER_SOURCE)  # `spread` leaves out what is too much
        )

    async def quotes(
        self, kind: HitType, seen: Seen, q: str, chunks: dict[uuid.UUID, int]
    ) -> dict[uuid.UUID, str]:
        """From chunks this search ranked for the actor, by source: the passage with the
        most of the query's words, those marked, or the chunk's beginning. Judged again
        here: nothing of a source out of sight or changed since (review RA12-6)."""
        plain = func.translate(SearchChunk.text, f"{START}{STOP}", "")
        source, version = seen.selected_columns
        sources = seen.where(source.in_(list(chunks))).cte("seen")
        on = and_(SearchChunk.source_id == sources.c.id, current(sources.c.version))
        rows = await self.session.execute(
            select(
                SearchChunk.source_id,
                SearchChunk.ordinal,
                func.ts_headline(GERMAN, plain, _any_word(q), _QUOTE),
            )
            .join(sources, on)
            .where(
                self._of(kind),
                tuple_(SearchChunk.source_id, SearchChunk.ordinal).in_(list(chunks.items())),
            )
        )
        return {row[0]: " ".join(row[2].split()) for row in rows}

    async def _rows(self, stmt: Select[uuid.UUID, int, float]) -> list[Chunk]:
        return [Chunk(*row) for row in await self.session.execute(stmt)]

    async def _tune(self) -> None:
        """For the index's statement. The iterative scan's settings exist from 0.8 on."""
        settings = {"hnsw.ef_search": str(EF_SEARCH), **dict.fromkeys(PLANNER, "off")}
        if await self._version() >= (0, 8):
            settings |= {
                "hnsw.iterative_scan": "relaxed_order",
                "hnsw.max_scan_tuples": str(MAX_SCAN_TUPLES),
            }
        for name, value in settings.items():
            await self.session.execute(select(func.set_config(name, value, True)))

    async def _version(self) -> tuple[int, ...]:
        """pgvector's, asked once per process."""
        if "vector" not in _versions:
            found = await self.session.scalar(
                text("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
            )
            _versions["vector"] = parsed(str(found or "0"))
        return _versions["vector"]


def parsed(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split(".")[:2] if part.isdigit())
