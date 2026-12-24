"""The judge of the search's measurement (`scripts/measure_search_report.py`)."""

import copy
from typing import Any

import pytest

from scripts.measure_search_report import ADDED_P95_MS, MIN_CALLS, RECALL_AT_20, misses, render


def _run() -> dict[str, Any]:
    def person(visible: int, share: float, way: str) -> dict[str, Any]:
        return {
            "visible": visible,
            "share": share,
            "ways": {way: MIN_CALLS},
            "index_leads": {"exact": False, "hnsw": True},
            "words_ms": [10.0] * MIN_CALLS,
            "hybrid_ms": [60.0] * MIN_CALLS,
            "recall_at_20": [1.0] * 40,
            "index_only_recall_at_20": [0.2] * 40,
        }

    return {
        "pgvector": "0.6.0",
        "people": {
            "all": person(17_000, 0.83, "hnsw"),
            "half": person(9_900, 0.5, "exact"),
            "few": person(1_500, 0.08, "exact"),
        },
    }


def test_the_targets_are_the_plans() -> None:
    assert (ADDED_P95_MS, RECALL_AT_20) == (150.0, 0.9)


def test_a_run_within_the_targets_misses_nothing() -> None:
    assert misses(_run()) == []
    assert "0.6.0" in render(_run())


@pytest.mark.parametrize(
    ("person", "field", "value", "named"),
    [
        ("half", "hybrid_ms", [161.0] * MIN_CALLS, "added"),
        ("all", "hybrid_ms", [161.0] * MIN_CALLS, "added"),
        ("half", "hybrid_ms", [10.0] * 5, "calls"),
        ("few", "recall_at_20", [0.8] * 40, "recall"),
        ("few", "share", 0.2, "share"),
        ("few", "index_leads", {"exact": True, "hnsw": True}, "exact"),
        ("all", "index_leads", {"exact": False, "hnsw": False}, "HNSW"),
        ("half", "visible", 5_000, "visible"),
        ("half", "visible", 10_001, "visible"),
    ],
)
def test_each_miss_is_named(person: str, field: str, value: Any, named: str) -> None:
    run = copy.deepcopy(_run())
    run["people"][person][field] = value
    (miss,) = misses(run)
    assert miss.startswith(person) and named in miss


def test_the_index_alone_is_shown_and_not_judged() -> None:
    assert "0.200" in render(_run())
