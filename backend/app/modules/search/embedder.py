"""The embedding model in this process (plan M5 rest decision 17, task 11).

`Embedder`: `name` (the model and its revision, `model.NAME`), `dimension`, and
`embed(texts, *, query)` → one normalised vector per text (a query gets the model's
prefix). Blocking: callers run it in `asyncio.to_thread`.

`problem(directory)` → why a directory holds no usable model, or None (no import, no
load). `load(directory)` → an `OnnxEmbedder`, or None (logged by code only: no directory, no
`model.MANIFEST`, another model or revision than the pinned one, a file missing, or
the runtime not installed). The runtime is ONNX (`onnxruntime`, `tokenizers`,
`numpy`), the extra `embedding` of the backend (`uv sync --extra embedding`), imported
only here and only when a model loads, so a process without it starts as ever and the
search stays full text. Task 10 measured the model through PyTorch
(`scripts/embedding_eval`); that its ONNX export gives the same vectors is not
measured here (`tests/test_embedder_model.py` checks the model card's example when
`HERD_TEST_EMBEDDING_MODEL_DIR` names a fetched model).

`loaded(settings)` loads once per process, on first use, from `HERD_MODEL_DIR`;
`forget()` for tests.
"""

import importlib
import json
import logging
import threading
from functools import cache
from pathlib import Path
from typing import Any, Protocol

from app.core.config import Settings
from app.modules.search import model

log = logging.getLogger(__name__)


class Embedder(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def dimension(self) -> int: ...

    def embed(self, texts: list[str], *, query: bool) -> list[list[float]]: ...


class OnnxEmbedder:
    def __init__(self, directory: Path, runtime: Any, tokenizers: Any, numpy: Any) -> None:
        self._np = numpy
        options = runtime.SessionOptions()
        options.intra_op_num_threads = 0
        self._session = runtime.InferenceSession(
            str(directory / model.ONNX), options, providers=["CPUExecutionProvider"]
        )
        self._inputs = {i.name for i in self._session.get_inputs()}
        editable = tokenizers.Tokenizer.from_file(str(directory / model.TOKENIZER))
        editable.truncation = tokenizers.Truncation(max_length=model.MAX_TOKENS)
        self._tokenizer = editable.compile()
        pad = self._tokenizer.token_to_id(model.PADDING)
        if pad is None:
            raise ValueError("the tokenizer has no padding token")
        self._padding = tokenizers.Padding(pad_id=pad, pad_token=model.PADDING)
        pooling = json.loads((directory / model.POOLING).read_text(encoding="utf-8"))
        self._cls = bool(pooling.get("pooling_mode_cls_token"))

    @property
    def name(self) -> str:
        return model.NAME

    @property
    def dimension(self) -> int:
        return model.DIMENSION

    def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
        if not texts:
            return []
        np = self._np
        prefix = model.QUERY_PREFIX if query else model.DOCUMENT_PREFIX
        encoded = self._tokenizer.encode_batch([prefix + t for t in texts], padding=self._padding)
        ids = np.array([e.ids for e in encoded], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encoded], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self._inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        hidden = self._session.run(None, {k: v for k, v in feed.items() if k in self._inputs})[0]
        if hidden.ndim == 2:  # the export pooled already
            pooled = hidden
        elif self._cls:
            pooled = hidden[:, 0]
        else:
            weights = mask[..., None].astype(hidden.dtype)
            pooled = (hidden * weights).sum(axis=1) / np.maximum(weights.sum(axis=1), 1e-9)
        norms = np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
        return [[float(x) for x in row] for row in pooled / norms]


def problem(directory: Path | None) -> str | None:
    """Why the directory holds no usable model (a code), None when it does; reads the
    manifest and looks at the files only (cheap: the API's answer asks it)."""
    if directory is None:
        return "search.model_missing"
    try:
        manifest = json.loads((directory / model.MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "search.model_missing"
    if manifest.get("model") != model.REPOSITORY or manifest.get("revision") != model.REVISION:
        return "search.model_unknown"
    if not all((directory / name).is_file() for name in model.FILES):
        return "search.model_incomplete"
    return None


def load(directory: Path | None) -> Embedder | None:
    if directory is None:
        return None
    if (code := problem(directory)) is not None:
        log.warning(code)
        return None
    assert directory is not None
    try:
        runtime = importlib.import_module("onnxruntime")
        tokenizers = importlib.import_module("tokenizers")
        numpy = importlib.import_module("numpy")
    except ImportError:
        log.warning("search.runtime_missing")
        return None
    try:
        return OnnxEmbedder(directory, runtime, tokenizers, numpy)
    except Exception as error:  # noqa: BLE001 - a broken model is no model; full text stays
        log.warning("search.model_unreadable", extra={"error": type(error).__name__})
        return None


_LOADING = threading.Lock()


@cache
def _loaded(directory: Path | None) -> Embedder | None:
    found = load(directory)
    if found is not None:
        log.info("search.model_loaded")
    return found


def _once(directory: Path | None) -> Embedder | None:
    with _LOADING:
        return _loaded(directory)


def loaded(settings: Settings) -> Embedder | None:
    """Blocking on first use (the model loads): call it in `asyncio.to_thread`."""
    return _once(settings.model_dir)


def forget() -> None:
    _loaded.cache_clear()
