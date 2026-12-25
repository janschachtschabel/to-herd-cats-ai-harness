"""`scripts/embedding_eval/compare_onnx.py`: its judgement and the texts both runs embed.
The runs themselves need the model (`.github/workflows/models.yml`)."""

import pytest

from scripts.embedding_eval import compare_onnx


def test_judged_by_the_lowest_cosine(capsys: pytest.CaptureFixture[str]) -> None:
    same = {"queries": [[1.0, 0.0]], "passages": [[0.6, 0.8], [1.0, 0.0]]}
    assert compare_onnx.judge(same, same)
    off = same | {"passages": [[0.6, 0.8], [0.8, 0.6]]}
    assert not compare_onnx.judge(same, off)
    assert "passages: 2 texts, cosine lowest 0.800000" in capsys.readouterr().out


def test_a_run_that_embedded_other_texts_is_no_comparison() -> None:
    one, two = ({"queries": [[1.0]] * n, "passages": [[1.0]]} for n in (1, 2))
    with pytest.raises(ValueError):
        compare_onnx.judge(one, two)


def test_the_passages_hold_the_longest_chunks() -> None:
    """RA11-11: the peak the workflow prints is the one the index can reach."""
    _, passages = compare_onnx.texts()
    assert len(set(passages)) == len(passages) >= compare_onnx.CHUNKS
    assert sum(len(text) >= 1_900 for text in passages) >= 3 * 8
