"""The judging half of `scripts/embedding_eval/variants.py`: which source answers first,
and when a reduced model file counts as good enough. The model itself runs in the
workflow Models."""

import pytest

from scripts.embedding_eval import variants
from scripts.embedding_eval.dataset import Pair

pytest.importorskip("numpy")


def _pair(*relevant: str) -> Pair:
    return Pair("p", "term", "?", relevant, "")


def test_a_source_ranks_by_its_best_chunk() -> None:
    owners = ["a", "a", "b", "c"]
    passages = [[0.0, 1.0], [0.9, 0.1], [0.8, 0.2], [1.0, 0.0]]
    found = variants.ranks([_pair("b"), _pair("a", "b")], [[1.0, 0.0]] * 2, owners, passages)
    assert found == [3, 2]


def test_good_enough_is_within_both_margins() -> None:
    full: list[int | None] = [1] * 100
    assert variants.good_enough(full, [1] * 97 + [None] * 3)
    assert not variants.good_enough(full, [1] * 96 + [None] * 4)
    assert not variants.good_enough(full, [1] * 90 + [2] * 10)  # found, but further down


def test_the_peak_starts_anew() -> None:
    variants.peak_mib()
    held = bytearray(64 * 1024 * 1024)
    held[::4096] = b"x" * len(held[::4096])
    high = variants.peak_mib()
    del held
    assert variants.peak_mib() <= high
