"""Metrics of the search by meaning (plan M5 rest, task 12), in the application's
registry. Labels are fixed words only, never a word of a query. Every one is made at
import, so `increase()` sees the first."""

from prometheus_client import Counter, Histogram

from app.core.metrics import REGISTRY

OUTCOMES = (
    "hybrid",
    "words",
    "no_model",
    "no_index",
    "loading",
    "timeout",
    "busy",
    "failed",
)
PATHS = ("exact", "hnsw", "hnsw_exact", "hnsw_short")

SEARCHES = Counter(
    "herd_search",
    "Searches with words in them, by what they became: hybrid (words and meaning), or "
    "full text only: words (a ticket's key, a quoted phrase or an excluded word), "
    "no_model (HERD_MODEL_DIR unset or without a usable model), no_index (no ready "
    "generation of this model), loading (the model is being loaded), timeout (no "
    "vector in time), busy (too many at once), failed (the model or the lookup raised).",
    ["outcome"],
    registry=REGISTRY,
)
NEAREST = Counter(
    "herd_search_nearest",
    "Questions for the nearest chunks, one per kind of source, by the way taken: exact "
    "(few chunks to see), hnsw (the index), hnsw_exact (the index gave too few), "
    "hnsw_short (too few, and too many to see to compute them all).",
    ["path"],
    registry=REGISTRY,
)
EMBEDDING = Histogram(
    "herd_search_embedding_seconds",
    "Time the model took for one query's vector, those that came too late included.",
    buckets=(0.01, 0.025, 0.05, 0.1, 0.2, 0.5, 1, 2, 5),
    registry=REGISTRY,
)
for _outcome in OUTCOMES:
    SEARCHES.labels(outcome=_outcome)
for _path in PATHS:
    NEAREST.labels(path=_path)


def counted(outcome: str) -> None:
    if outcome not in OUTCOMES:
        raise ValueError("an unknown outcome")
    SEARCHES.labels(outcome=outcome).inc()


def nearest(path: str) -> None:
    if path not in PATHS:
        raise ValueError("an unknown path")
    NEAREST.labels(path=path).inc()
