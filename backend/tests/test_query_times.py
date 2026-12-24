"""The judge of the query's own measurement with the real model
(`scripts/embedding_eval/query_times.py`; it runs in the workflow „Models“)."""

from app.modules.search.hybrid import AGENT_SIMILARITY, MIN_SIMILARITY
from app.modules.search.near import MAX_QUERY_CHARS, SLOTS, WAIT
from scripts.embedding_eval import query_times
from scripts.embedding_eval.query_times import FLOORS, best_alike, misses, shares
from tests.support.fake_embedder import FakeEmbedder

GOOD = [0.9] * 100
FAR = [0.0] * 100


def test_the_targets_come_from_the_search_itself() -> None:
    assert [floor for _, floor, _, _ in query_times.TARGETS] == [MIN_SIMILARITY, AGENT_SIMILARITY]
    assert (FLOORS[0], FLOORS[-1]) == (0.2, 0.35)
    assert MIN_SIMILARITY in FLOORS and AGENT_SIMILARITY in FLOORS
    assert misses([WAIT * 900] * 100, [AGENT_SIMILARITY] * 100, FAR) == []


def test_slow_queries_and_answers_below_the_floor_are_named() -> None:
    slow = [10.0] * 90 + [WAIT * 1000 + 1] * 10
    assert "p95" in misses(slow, GOOD, FAR)[0]
    (lost,) = misses([10.0] * 100, [0.5] * 94 + [MIN_SIMILARITY - 0.01] * 6, FAR)
    assert "people" in lost and "below" in lost


def test_noise_above_the_floor_is_named_too() -> None:
    """Review RA12-4: the other side of the floor was printed, never judged."""
    people, agents = misses([10.0] * 100, GOOD, [0.31] * 32 + [0.0] * 68)
    assert "people: 32.0% noise" in people and "agents: 32.0% noise" in agents
    assert shares(0.25, [0.2, 0.3], [0.25, 0.1, 0.1, 0.1]) == (0.5, 0.25)


def test_an_answer_counts_by_its_best_chunk() -> None:
    assert best_alike([1.0, 0.0], [[0.0, 1.0], [0.6, 0.8]]) == 0.6


def test_two_long_queries_and_a_batch_beside() -> None:
    texts = ["kurz", "noch ein  Text"]
    long = query_times.long_queries(texts)
    assert len(long) == SLOTS and {len(q) for q in long} == {MAX_QUERY_CHARS}
    model = FakeEmbedder()
    with query_times.indexing_beside(model, texts) as batches:
        while not batches:
            pass
    assert set(batches) == {query_times.BATCH}
    assert len(batches) == len(model.calls)
