"""Load one candidate and run it in a child process pinned to a number of cores.

The parent (`measure.py`) starts `python -m scripts.embedding_eval.models embed|rerank
...` with `OMP_NUM_THREADS` and friends set, so the libraries see only those cores
from their first import on; the child pins itself with `sched_setaffinity` too. Every
library is imported by name at run time (`importlib`): none of them is a dependency
of the app, and the app's type checks never see them.

`--dry-run` replaces the model by a hashing encoder (character trigrams into 256
dimensions) that only exercises the pipeline. A dry run is marked as such in every
file it writes and `report.py` refuses it.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

STARTED = time.perf_counter()

LIBRARIES = (
    "model2vec",
    "sentence-transformers",
    "transformers",
    "tokenizers",
    "torch",
    "onnxruntime",
    "optimum",
    "huggingface-hub",
    "safetensors",
    "numpy",
)
BATCH = 32
DRY_DIMENSION = 256


def thread_env(cores: int) -> dict[str, str]:
    """The environment a child on `cores` cores starts with."""
    env = dict(os.environ)
    for name in (
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "RAYON_NUM_THREADS",
    ):
        env[name] = str(cores)
    env["TOKENIZERS_PARALLELISM"] = "false"
    env["HF_HUB_OFFLINE"] = "1"
    env["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"
    return env


def _memory() -> dict[str, int]:
    """Resident set now and its peak, in KiB: /proc on Linux, else psutil (Windows,
    macOS; there the peak is the peak working set, or the resident set where none)."""
    status = Path("/proc/self/status")
    found: dict[str, int] = {}
    if status.exists():
        for line in status.read_text().splitlines():
            key, _, value = line.partition(":")
            if key in ("VmRSS", "VmHWM"):
                found[key] = int(value.split()[0])
        return found
    info = importlib.import_module("psutil").Process().memory_info()
    peak = getattr(info, "peak_wset", None) or info.rss
    return {"VmRSS": int(info.rss) // 1024, "VmHWM": int(peak) // 1024}


def _versions() -> dict[str, str]:
    found: dict[str, str] = {}
    for name in LIBRARIES:
        try:
            found[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    return found


def _numpy() -> Any:
    return importlib.import_module("numpy")


class Hashing:
    """Character trigrams hashed into a fixed space: a stand-in, never a result."""

    parameters = 0
    max_length = None

    def encode(self, texts: list[str]) -> Any:
        np = _numpy()
        out = np.zeros((len(texts), DRY_DIMENSION), dtype=np.float32)
        for row, text in enumerate(texts):
            padded = f"  {text.lower()}  "
            for i in range(len(padded) - 2):
                digest = hashlib.blake2b(padded[i : i + 3].encode(), digest_size=4)
                out[row, int.from_bytes(digest.digest()) % DRY_DIMENSION] += 1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.maximum(norms, 1e-12)


class HashingReranker:
    """Cosine of the hashing vectors: a stand-in reranker, never a result."""

    parameters = 0
    max_length = None

    def scores(self, query: str, passages: list[str]) -> list[float]:
        vectors = Hashing().encode([query, *passages])
        return [float(x) for x in vectors[1:] @ vectors[0]]


class Static:
    def __init__(self, path: str) -> None:
        module = importlib.import_module("model2vec")
        self.model = module.StaticModel.from_pretrained(path)
        self.parameters = int(self.model.embedding.shape[0] * self.model.embedding.shape[1])
        self.max_length = None

    def encode(self, texts: list[str]) -> Any:
        np = _numpy()
        out = np.asarray(self.model.encode(texts, batch_size=BATCH), dtype=np.float32)
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def _transformer_kwargs(entry: dict[str, Any]) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"device": "cpu", "trust_remote_code": entry["trust_remote_code"]}
    if entry.get("backend") == "onnx":
        kwargs["backend"] = "onnx"
        kwargs["model_kwargs"] = {"file_name": entry["onnx_file"]}
    if entry.get("config_kwargs"):
        kwargs["config_kwargs"] = dict(entry["config_kwargs"])
    if entry.get("dtype"):
        kwargs.setdefault("model_kwargs", {})["dtype"] = entry["dtype"]
    return kwargs


def _parameters(model: Any) -> int:
    try:
        return int(sum(p.numel() for p in model.parameters()))
    except (AttributeError, TypeError):
        return 0


class Transformer:
    def __init__(self, path: str, entry: dict[str, Any]) -> None:
        module = importlib.import_module("sentence_transformers")
        self.model = module.SentenceTransformer(path, **_transformer_kwargs(entry))
        self.parameters = _parameters(self.model)
        self.max_length = self.model.max_seq_length
        self.stored_prompts = dict(getattr(self.model, "prompts", {}) or {})

    def encode(self, texts: list[str]) -> Any:
        return self.model.encode(
            texts, batch_size=BATCH, normalize_embeddings=True, convert_to_numpy=True
        ).astype("float32")


class Reranker:
    def __init__(self, path: str, entry: dict[str, Any]) -> None:
        module = importlib.import_module("sentence_transformers")
        kwargs = _transformer_kwargs(entry)
        if entry.get("max_length"):
            kwargs["max_length"] = entry["max_length"]
        self.model = module.CrossEncoder(path, **kwargs)
        self.parameters = _parameters(self.model)
        self.max_length = getattr(self.model, "max_length", None)

    def scores(self, query: str, passages: list[str]) -> list[float]:
        found = self.model.predict([(query, p) for p in passages], batch_size=BATCH)
        return [float(x) for x in found]


def _pin(cores: int) -> None:
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, set(range(cores)))
    else:
        importlib.import_module("psutil").Process().cpu_affinity(list(range(cores)))
    try:
        torch = importlib.import_module("torch")
    except ImportError:
        return
    torch.set_num_threads(cores)


def _embed(args: argparse.Namespace) -> dict[str, Any]:
    np = _numpy()
    task = json.loads(Path(args.task).read_text())
    entry = task["entry"]
    _pin(args.cores)
    imported = time.perf_counter()
    if args.dry_run:
        model: Any = Hashing()
    elif entry["library"] == "model2vec":
        model = Static(task["path"])
    else:
        model = Transformer(task["path"], entry)
    loaded = time.perf_counter()
    queries = [entry["query_prefix"] + q for q in task["queries"]]
    first = model.encode(queries[:1])
    warm = time.perf_counter()
    after_load = _memory()
    vectors = [first[0]]
    seconds = []
    for text in queries[1:]:
        began = time.perf_counter()
        vectors.append(model.encode([text])[0])
        seconds.append(time.perf_counter() - began)
    after_queries = _memory()
    documents = [
        entry["document_template"].format(title=c["title"], text=c["text"]) for c in task["chunks"]
    ]
    began = time.perf_counter()
    chunk_vectors = model.encode(documents)
    corpus_seconds = time.perf_counter() - began
    out = Path(args.out)
    np.save(out / "queries.npy", np.stack(vectors))
    np.save(out / "chunks.npy", chunk_vectors)
    return {
        "cores": args.cores,
        "dry_run": args.dry_run,
        "dimension": int(chunk_vectors.shape[1]),
        "parameters": model.parameters,
        "max_length": model.max_length,
        "stored_prompts": getattr(model, "stored_prompts", {}),
        "cold_start_seconds": warm - STARTED,
        "import_seconds": imported - STARTED,
        "load_seconds": loaded - imported,
        "query_seconds": seconds,
        "corpus_seconds": corpus_seconds,
        "chunks": len(documents),
        "rss_kib_after_load": after_load["VmRSS"],
        "peak_kib_after_queries": after_queries["VmHWM"],
        "peak_kib_after_corpus": _memory()["VmHWM"],
        "libraries": _versions(),
    }


def _rerank(args: argparse.Namespace) -> dict[str, Any]:
    task = json.loads(Path(args.task).read_text())
    _pin(args.cores)
    imported = time.perf_counter()
    model: Any = HashingReranker() if args.dry_run else Reranker(task["path"], task["entry"])
    loaded = time.perf_counter()
    scores = []
    seconds = []
    for item in task["items"]:
        began = time.perf_counter()
        scores.append(model.scores(item["query"], item["passages"]))
        seconds.append(time.perf_counter() - began)
    return {
        "cores": args.cores,
        "dry_run": args.dry_run,
        "parameters": model.parameters,
        "max_length": model.max_length,
        "import_seconds": imported - STARTED,
        "load_seconds": loaded - imported,
        "query_seconds": seconds,
        "scores": scores,
        "peak_kib": _memory()["VmHWM"],
        "libraries": _versions(),
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="models")
    parser.add_argument("kind", choices=("embed", "rerank"))
    parser.add_argument("--task", required=True, help="JSON written by measure.py")
    parser.add_argument("--cores", type=int, required=True)
    parser.add_argument("--out", required=True, help="directory for the results")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    result = _embed(args) if args.kind == "embed" else _rerank(args)
    Path(args.out, "result.json").write_text(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
