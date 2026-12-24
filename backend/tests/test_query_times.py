"""The judge of the query's own measurement with the real model
(`scripts/embedding_eval/query_times.py`; it runs in the workflow „Models“)."""

from app.modules.search.hybrid import MIN_SIMILARITY
from app.modules.search.near import WAIT
from scripts.embedding_eval.query_times import MAX_BELOW, best_alike, misses


def test_the_targets_come_from_the_search_itself() -> None:
    assert MAX_BELOW == 0.05
    assert misses([WAIT * 900] * 100, [MIN_SIMILARITY] * 100) == []


def test_slow_queries_and_answers_below_the_floor_are_named() -> None:
    slow = [10.0] * 90 + [WAIT * 1000 + 1] * 10
    assert "p95" in misses(slow, [0.5] * 100)[0]
    below = [0.5] * 94 + [MIN_SIMILARITY - 0.01] * 6
    assert "below" in misses([10.0] * 100, below)[0]


def test_an_answer_counts_by_its_best_chunk() -> None:
    assert best_alike([1.0, 0.0], [[0.0, 1.0], [0.6, 0.8]]) == 0.6
