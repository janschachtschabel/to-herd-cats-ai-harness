"""Does the app's ONNX embedder give nearly the vectors the comparison measured under
PyTorch? (plan M5 rest Task 11: the choice of model rests on the PyTorch run. The app runs
the weights in 8 bits since 25 December 2026, so the vectors are close, not the same.)

    python -m scripts.embedding_eval.compare_onnx onnx MODEL_DIR OUT.json
    python -m scripts.embedding_eval.compare_onnx torch - OUT.json
    python -m scripts.embedding_eval.compare_onnx judge ONNX.json TORCH.json

`onnx` runs `app.modules.search.embedder` on the directory `fetch-embedding-model`
filled; `torch` the candidate as `candidates.json` pins it, through sentence-transformers
(an environment of its own, `README.md`). Both embed the same texts: every question of
`data/pairs.jsonl`, `CHUNKS` chunks spread over the corpus and its `LONGEST` longest
(close to the 2,000 characters a chunk may have, the most memory the index asks for), so
the peak of `onnx` is the worker's. `judge` prints the lowest and the mean cosine per
kind and ends with 1 when any lies below `MIN_COSINE`: another text's vector is far below
it (`query_times.py`: half of them under 0.2), and the measurement that chose the file saw
0.926 at the lowest (`docs/entscheidungen/2026-12-embedding.md`). Each run prints its time and
its peak resident memory. Used by `.github/workflows/models.yml`.
"""

import importlib
import json
import math
import resource
import sys
import time
from pathlib import Path
from typing import Any

from scripts.embedding_eval import dataset

CHUNKS = 120
LONGEST = 40
MIN_COSINE = 0.9
CANDIDATE = "snowflake-arctic-embed-m-v2.0"


def texts() -> tuple[list[str], list[str]]:
    questions = [pair.question for pair in dataset.pairs()]
    chunks = dataset.chunks(dataset.sources())
    step = max(1, len(chunks) // CHUNKS)
    spread = [chunk.text for chunk in chunks[::step][:CHUNKS]]
    longest = sorted((chunk.text for chunk in chunks), key=len, reverse=True)[:LONGEST]
    return questions, list(dict.fromkeys([*spread, *longest]))


def with_onnx(directory: str) -> dict[str, Any]:
    from app.modules.search import embedder

    loaded = embedder.load(Path(directory))
    if loaded is None:
        raise SystemExit(f"no usable model in {directory}: {embedder.problem(Path(directory))}")
    questions, passages = texts()
    began = time.monotonic()
    out = {
        "queries": loaded.embed(questions, query=True),
        "passages": loaded.embed(passages, query=False),
    }
    return out | {"seconds": time.monotonic() - began}


def with_torch(_: str) -> dict[str, Any]:
    from scripts.embedding_eval import models

    data = json.loads((Path(__file__).parent / "data" / "candidates.json").read_text("utf-8"))
    entry = data["embedders"][CANDIDATE]
    hub = importlib.import_module("huggingface_hub")
    model = models.Transformer(
        hub.snapshot_download(entry["repo"], revision=entry["revision"]), entry
    )
    questions, passages = texts()
    began = time.monotonic()
    out = {
        "queries": model.encode([entry["query_prefix"] + q for q in questions]).tolist(),
        "passages": model.encode(passages).tolist(),
    }
    return out | {"seconds": time.monotonic() - began}


def cosine(a: list[float], b: list[float]) -> float:
    dot = math.fsum(x * y for x, y in zip(a, b, strict=True))
    return dot / math.sqrt(math.fsum(x * x for x in a) * math.fsum(y * y for y in b))


def judge(onnx: dict[str, Any], torch: dict[str, Any]) -> bool:
    good = True
    for kind in ("queries", "passages"):
        found = [cosine(a, b) for a, b in zip(onnx[kind], torch[kind], strict=True)]
        good = good and min(found) >= MIN_COSINE
        mean = math.fsum(found) / len(found)
        print(f"{kind}: {len(found)} texts, cosine lowest {min(found):.6f}, mean {mean:.6f}")
    return good


def main(argv: list[str]) -> int:
    match argv:
        case ["onnx" | "torch" as kind, source, out]:
            result = with_onnx(source) if kind == "onnx" else with_torch(source)
            Path(out).write_text(json.dumps(result), encoding="utf-8")
            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024
            count = len(result["queries"]) + len(result["passages"])
            print(f"{kind}: {count} texts in {result['seconds']:.1f} s, peak memory {peak} MiB")
            return 0
        case ["judge", onnx, torch]:
            read = [json.loads(Path(p).read_text(encoding="utf-8")) for p in (onnx, torch)]
            return 0 if judge(*read) else 1
        case _:
            print(__doc__, file=sys.stderr)
            return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
