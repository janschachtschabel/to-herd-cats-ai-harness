"""Review of M5 rest Task 11 (RA11-12): the embedder against the installed ONNX
Runtime itself, not a stand-in. This one passes; it closes the gap that
`test_embedder.py` leaves (`_Session` stands in for `onnxruntime`): a release that
renames `SessionOptions`, `InferenceSession(..., providers=)`, `get_inputs` or `run`
fails here without the real model. The ONNX file is written by hand (no `onnx`
package): `out = Cast(input_ids) + Cast(attention_mask)`, two-dimensional, so the
embedder takes it as pooled already and only normalises."""

import json
from pathlib import Path

import pytest

from app.modules.search import embedder, model


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        low, n = n & 0x7F, n >> 7
        out.append(low | (0x80 if n else 0))
        if not n:
            return bytes(out)


def _s(no: int, data: bytes | str) -> bytes:
    raw = data.encode() if isinstance(data, str) else data
    return _varint(no << 3 | 2) + _varint(len(raw)) + raw


def _i(no: int, n: int) -> bytes:
    return _varint(no << 3) + _varint(n)


def _value(name: str, elem: int) -> bytes:
    dims = b"".join(_s(1, _s(2, p)) for p in ("n", "l"))
    return _s(1, name) + _s(2, _s(1, _i(1, elem) + _s(2, dims)))


def _cast(src: str, dst: str) -> bytes:
    return _s(1, src) + _s(2, dst) + _s(4, "Cast") + _s(5, _s(1, "to") + _i(3, 1) + _i(20, 2))


def tiny_onnx() -> bytes:
    graph = (
        _s(1, _cast("input_ids", "a"))
        + _s(1, _cast("attention_mask", "b"))
        + _s(1, _s(1, "a") + _s(1, "b") + _s(2, "out") + _s(4, "Add"))
        + _s(2, "g")
        + _s(11, _value("input_ids", 7))
        + _s(11, _value("attention_mask", 7))
        + _s(12, _value("out", 1))
    )
    return _i(1, 8) + _s(8, _s(1, "") + _i(2, 13)) + _s(7, graph)


def test_ra11_12_the_embedder_runs_on_the_installed_onnx_runtime(tmp_path: Path) -> None:
    pytest.importorskip("onnxruntime")
    pytest.importorskip("tokenizers")
    manifest = {"model": model.REPOSITORY, "revision": model.REVISION}
    (tmp_path / model.MANIFEST).write_text(json.dumps(manifest))
    for name in model.FILES:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("{}")
    (tmp_path / model.ONNX).write_bytes(tiny_onnx())
    vocab = {"<s>": 0, "<pad>": 1, "</s>": 2, "<unk>": 3, "a": 4, "query:": 5}
    tokenizer = {
        "version": "1.0",
        "truncation": None,
        "padding": None,
        "added_tokens": [],
        "normalizer": None,
        "pre_tokenizer": {"type": "WhitespaceSplit"},
        "post_processor": None,
        "decoder": None,
        "model": {"type": "WordLevel", "vocab": vocab, "unk_token": "<unk>"},
    }
    (tmp_path / model.TOKENIZER).write_text(json.dumps(tokenizer))
    (tmp_path / model.POOLING).write_text('{"pooling_mode_cls_token": true}')
    loaded = embedder.load(tmp_path)
    assert loaded is not None
    short, long = loaded.embed(["a", "a a a"], query=False)
    # ids + mask: [5, 1, 1] and [5, 5, 5], normalised
    assert short == pytest.approx([5 / 27**0.5, 1 / 27**0.5, 1 / 27**0.5])
    assert long == pytest.approx([1 / 3**0.5] * 3)
    (query,) = loaded.embed(["a"], query=True)
    assert query == pytest.approx([6 / 61**0.5, 5 / 61**0.5])
