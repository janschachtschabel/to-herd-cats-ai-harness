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
search stays full text. Task 10 measured the model through PyTorch; the workflow
„Models“ compares its ONNX export with that (`scripts/embedding_eval/compare_onnx.py`)
and runs `tests/test_embedder_model.py` against the fetched files.

Memory and cores (review M5 RA11-10, RA11-11): `by_length(texts, size)` gives the
batches, texts of a like length together, so little is padding; the runtime keeps no
arena for the largest batch it ever saw; `threads(role, cores)`: indexing takes at
most half of the cores this process may use (`cores()`: its affinity and its cgroup's
quota), a query in the API up to four, a process that does both (role `all`) at most
half and at most four.

`loaded(settings)` loads once per process, on first use, from `HERD_MODEL_DIR`, and
tries a failed load again after `RETRY_SECONDS`: a model fetched later is found
without a restart. `at_hand(settings)` only looks (a search's request, `near.py`).
`forget()` for tests.
"""

import importlib
import json
import logging
import os
import threading
import time
from pathlib import Path
from typing import Any, Protocol

from app.core.config import Settings
from app.modules.search import model

log = logging.getLogger(__name__)

RETRY_SECONDS = 300.0
QUERY_THREADS = 4
CPU_MAX = Path("/sys/fs/cgroup/cpu.max")


class Embedder(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def dimension(self) -> int: ...

    def embed(self, texts: list[str], *, query: bool) -> list[list[float]]: ...


def by_length(texts: list[str], size: int) -> list[list[int]]:
    """The texts' places in batches of at most `size`, the longest first."""
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]), reverse=True)
    return [order[at : at + size] for at in range(0, len(order), size)]


def cores() -> int:
    """The cores this process may use, by its affinity and its cgroup's quota."""
    found = os.process_cpu_count() or 1
    try:
        quota, period = CPU_MAX.read_text(encoding="ascii").split()
        return max(1, min(found, int(quota) // int(period)))
    except (OSError, ValueError):  # no cgroup v2, or no quota ("max")
        return found


def threads(role: str, found: int) -> int:
    half = max(1, found // 2)
    if role == "worker":
        return half
    return min(QUERY_THREADS, half if role == "all" else found)


class OnnxEmbedder:
    def __init__(
        self, directory: Path, runtime: Any, tokenizers: Any, numpy: Any, *, intra_op: int = 1
    ) -> None:
        self._np = numpy
        options = runtime.SessionOptions()
        options.intra_op_num_threads = intra_op
        options.enable_cpu_mem_arena = False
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


def load(directory: Path | None, *, role: str = "worker") -> Embedder | None:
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
        return OnnxEmbedder(directory, runtime, tokenizers, numpy, intra_op=threads(role, cores()))
    except Exception as error:  # noqa: BLE001 - a broken model is no model; full text stays
        log.warning("search.model_unreadable", extra={"error": type(error).__name__})
        return None


_LOADING = threading.Lock()
# What the last load gave, by directory: a model for good, None until it is tried again.
_LOADED: dict[Path, tuple[Embedder | None, float]] = {}


def loaded(settings: Settings) -> Embedder | None:
    """Blocking on first use (the model loads): call it in `asyncio.to_thread`."""
    directory = settings.model_dir
    if directory is None:
        return None
    with _LOADING:
        found, at = _LOADED.get(directory, (None, 0.0))
        now = time.monotonic()
        if found is None and (directory not in _LOADED or now - at >= RETRY_SECONDS):
            found = load(directory, role=settings.role)
            _LOADED[directory] = (found, now)
            if found is not None:
                log.info("search.model_loaded")
        return found


def at_hand(settings: Settings) -> tuple[Embedder | None, bool]:
    """The model if this process holds it, and whether a load was tried; never waits."""
    found = _LOADED.get(settings.model_dir) if settings.model_dir is not None else None
    return (None, False) if found is None else (found[0], True)


def forget() -> None:
    _LOADED.clear()
