"""`scripts/embedding_eval/compare_onnx.py`: its judgement and the texts both runs embed.
The runs themselves need the model (`.github/workflows/models.yml`)."""

import pytest

from scripts.embedding_eval import compare_onnx


def test_judged_by_the_lowest_cosine(capsys: pytest.CaptureFixture[str]) -> None:
    same = {"queries": [[1.0, 0.0]], "passages": [[0.6, 0.8], [1.0, 0.0]]}
    assert compare_onnx.judge(same, same)
    off = same | {"passages": [[0.6, 0.8], [0.9, 0.3]]}
    assert not compare_onnx.judge(same, off)
    assert "passages: 2 texts, cosine lowest 0.948683" in capsys.readouterr().out


def test_a_run_that_embedded_other_texts_is_no_comparison() -> None:
    one, two = ({"queries": [[1.0]] * n, "passages": [[1.0]]} for n in (1, 2))
    with pytest.raises(ValueError):
        compare_onnx.judge(one, two)
