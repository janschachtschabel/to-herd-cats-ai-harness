"""The embedding comparison's pure parts (plan M5 rest, Task 10): chunking, the pairs'
checks, the fusion and the rule of decision 14. The measurement itself needs the
models and a database of its own (`scripts/embedding_eval/README.md`)."""

from __future__ import annotations

from typing import Any

from scripts.embedding_eval import dataset, report, search
from scripts.embedding_eval.dataset import Pair, Source


def test_chunks_stay_within_the_limit_and_carry_an_overlap() -> None:
    text = "# Titel\n\n" + "\n\n".join(f"Absatz {i}. " + "Wort " * 120 for i in range(12))
    found = dataset.split(text)
    assert len(found) > 1
    assert all(len(chunk) <= dataset.CHUNK_CHARS for chunk in found)
    for before, after in zip(found, found[1:], strict=False):
        carried = after.split("\n\n", 1)[0]
        assert 0 < len(carried) <= dataset.OVERLAP
        assert before.endswith(carried)


def test_a_long_word_is_cut_not_lost() -> None:
    found = dataset.split("y" * 9_000)
    assert all(len(chunk) <= dataset.CHUNK_CHARS for chunk in found)
    assert "".join(c.split("\n\n")[-1] for c in found) == "y" * 9_000


def test_the_check_names_what_does_not_hold() -> None:
    sources = [Source("A#x", "page", "A", "Die Sitzung endet nach 24 Stunden.")]
    pairs = [
        Pair("p1", "paraphrase", "Wann endet die Sitzung?", ("A#x",), "endet nach 24 Stunden"),
        Pair("p1", "typo", "sitzng", ("A#x",), "24 Stunden"),
        Pair("p2", "guess", "?", ("A#x",), "Sitzung"),
        Pair("p3", "term", "x", ("B#y",), "x"),
        Pair("p4", "term", "x", ("A#x",), "48 Stunden"),
    ]
    problems = dataset.check(sources, pairs)
    assert problems == [
        "p1: id twice",
        "p2: kind 'guess'",
        "p3: unknown source ['B#y']",
        "p4: evidence not in A#x",
    ]


def test_the_committed_pairs_are_enough_and_of_known_kinds() -> None:
    pairs = dataset.pairs()
    assert len(pairs) >= 150
    assert {p.kind for p in pairs} == set(dataset.KINDS)
    assert len({p.id for p in pairs}) == len(pairs)


def test_fusion_is_decision_18() -> None:
    full_text = search.positions(["a", "b", "c"])
    vector = {"c": 1, "d": 3, "a": 7}
    fused = search.rrf(full_text, vector)
    assert fused == ["c", "a", "b", "d"]
    assert search.first_relevant(fused, ["d", "b"]) == 3
    assert search.first_relevant(fused, ["z"]) is None


def test_recall_and_mrr_count_the_first_ten() -> None:
    ranks = [1, 2, 10, 11, None]
    assert report.recall(ranks) == 3 / 5
    assert report.mrr(ranks) == (1 + 1 / 2 + 1 / 10) / 5


def _row(recall: float, mrr: float, parameters: int, api_mib: float, **entry: Any) -> Any:
    return {
        "recall": {"hybrid": [recall]},
        "mrr": {"hybrid": [mrr]},
        "parameters": parameters,
        "api_mib": [api_mib],
        "model": {"licence": entry.pop("licence", "apache-2.0"), "entry": entry},
    }


def test_the_static_model_wins_within_the_margins() -> None:
    rows = {
        "static": _row(0.80, 0.60, 100, 50, licence="mit", static=True),
        "big": _row(0.83, 0.63, 500_000_000, 900),
    }
    assert report.verdict(rows)[0] == "static"


def test_else_the_smallest_within_the_margins_then_less_memory() -> None:
    rows = {
        "static": _row(0.70, 0.60, 100, 50, static=True),
        "small": _row(0.82, 0.61, 97_000_000, 600),
        "small-onnx": _row(0.81, 0.61, 97_000_000, 300),
        "big": _row(0.84, 0.63, 568_000_000, 2_000),
    }
    assert report.verdict(rows)[0] == "small-onnx"


def test_else_the_best_under_600m_and_never_a_foreign_licence() -> None:
    rows = {
        "static": _row(0.60, 0.40, 100, 50, static=True),
        "mid": _row(0.75, 0.55, 300_000_000, 900),
        "huge": _row(0.90, 0.80, 1_100_000_000, 4_000),
        "closed": _row(0.95, 0.90, 200_000_000, 900, licence="cc-by-nc-4.0"),
    }
    choice, notes = report.verdict(rows)
    assert choice == "mid"
    assert "`closed` excluded: licence cc-by-nc-4.0" in notes
