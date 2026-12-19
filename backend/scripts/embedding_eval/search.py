"""The three searches of the comparison on a database of its own (plan M5 rest).

Full text is the app's: a source's vector is `setweight(to_tsvector('german', title),
'A') || setweight(to_tsvector('simple', title), 'A') || setweight(to_tsvector('german',
text), 'B')` (`app/modules/wiki/models.py`), the query `websearch_to_tsquery('german',
q) || websearch_to_tsquery('simple', q)`, the score `ts_rank_cd` plus 1.0 when the
title starts with a question of at most 50 characters (`search/repository.py`), best
first, then by id. Vectors are chunks under HNSW by cosine distance; a source counts with
its best chunk. Hybrid is decision 18: the best 200 of each list, `Σ 1/(60 + rank)`.
psycopg is imported by name (`importlib`): it is no dependency of the app.
"""

from __future__ import annotations

import importlib
import os
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from scripts.embedding_eval.dataset import Chunk, Source

CANDIDATES = 200
RRF_K = 60
PREFIX_MAX_CHARS = 50
EF_SEARCH = 200

_SOURCES = """
CREATE TABLE IF NOT EXISTS eval_source (
    id text PRIMARY KEY,
    title text NOT NULL,
    text text NOT NULL,
    tsv tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('german'::regconfig, title), 'A') ||
        setweight(to_tsvector('simple'::regconfig, title), 'A') ||
        setweight(to_tsvector('german'::regconfig, text), 'B')
    ) STORED
);
CREATE INDEX IF NOT EXISTS ix_eval_source_tsv ON eval_source USING gin (tsv);
"""

_FULL_TEXT = """
SELECT id FROM (
    SELECT s.id,
           ts_rank_cd(s.tsv, q.query)
             + CASE WHEN %(prefix)s AND lower(s.title) LIKE %(pattern)s ESCAPE '\\'
                    THEN 1.0 ELSE 0.0 END AS score
    FROM eval_source s,
         (SELECT websearch_to_tsquery('german', %(q)s)
                 || websearch_to_tsquery('simple', %(q)s) AS query) q
    WHERE s.tsv @@ q.query
       OR (%(prefix)s AND lower(s.title) LIKE %(pattern)s ESCAPE '\\')
) ranked
ORDER BY score DESC, id
LIMIT %(limit)s
"""

_BEST_CHUNK = """
SELECT DISTINCT ON (source_id) source_id, ordinal
FROM {table}, (SELECT websearch_to_tsquery('german', %(q)s)
                      || websearch_to_tsquery('simple', %(q)s) AS query) q
WHERE source_id = ANY(%(ids)s)
ORDER BY source_id,
         ts_rank_cd(to_tsvector('german', text), q.query) DESC,
         ordinal
"""


def database_url() -> str:
    """`HERD_MEASURE_DATABASE_URL` in libpq form (an `+asyncpg` dialect is dropped)."""
    url = os.environ.get("HERD_MEASURE_DATABASE_URL", "")
    if not url:
        raise SystemExit("HERD_MEASURE_DATABASE_URL is not set")
    return url.replace("postgresql+asyncpg://", "postgresql://", 1)


def refuse_foreign(url: str, own_database: bool) -> None:
    name = urlsplit(url).path.lstrip("/")
    if "measure" not in name and not own_database:
        raise SystemExit(f"refusing database {name!r}: its name holds no 'measure'")


def connect(url: str) -> Any:
    psycopg = importlib.import_module("psycopg")
    connection = psycopg.connect(url, autocommit=True)
    connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
    connection.execute(f"SET hnsw.ef_search = {EF_SEARCH}")
    return connection


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def load_sources(connection: Any, sources: Sequence[Source]) -> None:
    connection.execute(_SOURCES)
    connection.execute("TRUNCATE eval_source")
    with connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO eval_source (id, title, text) VALUES (%s, %s, %s)",
            [(s.id, s.title, s.text) for s in sources],
        )
    connection.execute("ANALYZE eval_source")


def table_of(name: str) -> str:
    return "eval_chunk_" + "".join(ch if ch.isalnum() else "_" for ch in name.lower())


def _literal(vector: Sequence[float]) -> str:
    return "[" + ",".join(f"{float(x):.7g}" for x in vector) + "]"


def load_chunks(connection: Any, name: str, chunks: Sequence[Chunk], vectors: Any) -> str:
    table = table_of(name)
    dimension = len(vectors[0])
    connection.execute(f"DROP TABLE IF EXISTS {table}")
    connection.execute(
        f"CREATE TABLE {table} (id serial PRIMARY KEY, source_id text NOT NULL, "
        f"ordinal int NOT NULL, text text NOT NULL, embedding vector({dimension}) NOT NULL)"
    )
    with connection.cursor() as cursor:
        cursor.executemany(
            f"INSERT INTO {table} (source_id, ordinal, text, embedding) "  # noqa: S608 - table_of
            "VALUES (%s, %s, %s, %s)",
            [
                (c.source_id, c.ordinal, c.text, _literal(v))
                for c, v in zip(chunks, vectors, strict=True)
            ],
        )
    connection.execute(f"CREATE INDEX ON {table} USING hnsw (embedding vector_cosine_ops)")
    connection.execute(f"ANALYZE {table}")
    return table


def full_text(connection: Any, question: str) -> list[str]:
    prefix = len(question) <= PREFIX_MAX_CHARS
    rows = connection.execute(
        _FULL_TEXT,
        {
            "q": question,
            "prefix": prefix,
            "pattern": _escape_like(question.lower()) + "%",
            "limit": CANDIDATES,
        },
    ).fetchall()
    return [row[0] for row in rows]


@dataclass(frozen=True)
class VectorHits:
    """Sources by their best chunk: its rank among the 200 chunks and its ordinal."""

    sources: list[str]
    ranks: dict[str, int]
    best_ordinal: dict[str, int]


def nearest(connection: Any, table: str, vector: Sequence[float]) -> VectorHits:
    """The 200 nearest chunks under the HNSW index, as sources by their best chunk."""
    rows = connection.execute(
        f"SELECT source_id, ordinal FROM {table} "  # noqa: S608 - a name from table_of
        "ORDER BY embedding <=> %s::vector LIMIT %s",
        (_literal(vector), CANDIDATES),
    ).fetchall()
    sources: list[str] = []
    ranks: dict[str, int] = {}
    best: dict[str, int] = {}
    for rank, (source_id, ordinal) in enumerate(rows, start=1):
        if source_id not in best:
            best[source_id] = ordinal
            ranks[source_id] = rank
            sources.append(source_id)
    return VectorHits(sources, ranks, best)


def nearest_exact(
    chunk_sources: Sequence[str], chunk_vectors: Any, vector: Any, limit: int = CANDIDATES
) -> dict[str, int]:
    """The same ranks without the index (numpy, exact), to see what HNSW loses."""
    np = importlib.import_module("numpy")
    distances = 1.0 - chunk_vectors @ vector
    order = np.argsort(distances, kind="stable")[:limit]
    found: dict[str, int] = {}
    for rank, index in enumerate(order, start=1):
        found.setdefault(chunk_sources[int(index)], rank)
    return found


def positions(ranked: Sequence[str]) -> dict[str, int]:
    """Ranks from 1 of a list of sources."""
    return {source_id: rank for rank, source_id in enumerate(ranked, start=1)}


def rrf(*ranks: dict[str, int]) -> list[str]:
    """Decision 18: `Σ 1/(60 + rank)` over the lists, best first, then by id.

    A full-text source's rank is its place among the 200 full-text hits; a vector
    source's is its best chunk's place among the 200 nearest chunks.
    """
    scores: dict[str, float] = {}
    for found in ranks:
        for source_id, rank in found.items():
            scores[source_id] = scores.get(source_id, 0.0) + 1.0 / (RRF_K + rank)
    return sorted(scores, key=lambda s: (-scores[s], s))


def best_chunks(connection: Any, table: str, question: str, ids: Sequence[str]) -> dict[str, int]:
    """For sources only full text found: the chunk ranking best for the question."""
    if not ids:
        return {}
    rows = connection.execute(
        _BEST_CHUNK.format(table=table), {"q": question, "ids": list(ids)}
    ).fetchall()
    return {row[0]: row[1] for row in rows}


def first_relevant(ranked: Sequence[str], relevant: Sequence[str]) -> int | None:
    """The 1-based rank of the first relevant source, None when none is listed."""
    wanted = set(relevant)
    for rank, source_id in enumerate(ranked, start=1):
        if source_id in wanted:
            return rank
    return None
