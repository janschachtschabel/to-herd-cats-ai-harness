"""Reciprocal rank fusion (plan M5 rest decision 18, task 12), pure."""

import uuid

import pytest

from app.modules.search.fusion import Found, fused, rrf

A, B, C, D = (uuid.UUID(int=n) for n in range(1, 5))


def test_rrf_adds_one_over_sixty_and_the_rank() -> None:
    assert rrf([1, 3]) == pytest.approx(1 / 61 + 1 / 63)
    assert rrf([None, 2]) == pytest.approx(1 / 62)
    assert rrf([None, None]) == 0.0


def test_found_by_both_comes_before_found_by_one() -> None:
    order = fused([Found("page", A, 9.0), Found("page", B, 1.0)], [("page", B, 0), ("page", C, 4)])
    assert [c.id for c in order] == [B, A, C]
    assert [c.chunk for c in order] == [0, None, 4]
    assert [c.by_words for c in order] == [True, True, False]


def test_words_alone_keep_the_order_of_the_full_text_search_over_every_kind() -> None:
    words = [Found("ticket", B, 0.4), Found("page", A, 0.4), Found("message", C, 2.0)]
    assert [c.id for c in fused(words, [])] == [C, A, B]  # best score first, then the id


def test_a_source_counts_with_its_best_chunk() -> None:
    chunks = [("page", A, 7), ("page", B, 0), ("page", A, 1), ("ticket", D, 0)]
    order = fused([], chunks)
    assert [(c.id, c.chunk) for c in order] == [(A, 7), (B, 0), (D, 0)]
    assert [c.score for c in order] == [rrf([1]), rrf([2]), rrf([4])]


def test_equal_scores_go_by_id() -> None:
    order = fused([Found("page", B, 1.0)], [("page", A, 0)])
    assert [c.id for c in order] == [A, B]
