"""Which ONNX file of the pinned revision should the app run (Jan, 25 December 2026: a
int8 one, about 1.2 GB of memory at the peak)? The repository holds more than one 8-bit
file; this measures each against the full one (`onnx/model.onnx`, fp32).

    python -m scripts.embedding_eval.variants fetch DIR
    python -m scripts.embedding_eval.variants quality DIR FILE BATCH OUT.json
    python -m scripts.embedding_eval.variants memory DIR FILE BATCH [plain|lean]
    python -m scripts.embedding_eval.variants judge FP32.json OTHER.json…

`fetch` prints every file below `onnx/` with its size and SHA-256 and fetches the
candidates (`CANDIDATES`, equal files once) checked against the commit. `quality` embeds
all questions and all chunks, `BATCH` at a time, and times both. `memory` is a process
of its own per setting: the peak while loading, while two of the longest queries run at
once (`near.SLOTS`), and while the `LONGEST` longest chunks are indexed; `lean` turns off
what the runtime keeps a second copy of the weights for (prepacking) and its memory
plans. `judge` prints recall@10 and MRR (exact search by meaning alone, the harder test:
the app adds the words), per kind of question too, the cosine to fp32 and both shares at
the search's floors, and says per file whether it is `GOOD ENOUGH`.

The rule, fixed before the first run: at most `RECALL_MARGIN` and `MRR_MARGIN` below
fp32 (the margins the choice of model used). Used by `.github/workflows/models.yml`.
"""

import json
import sys
import time
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from app.modules.search import embedder, model
from app.modules.search.near import SLOTS
from app.stack import fetch_model, hub_files
from scripts.embedding_eval import dataset
from scripts.embedding_eval.query_times import (
    TARGETS,
    best_alike,
    long_queries,
    resident_mib,
    shares,
    timed,
)
from scripts.embedding_eval.report import KINDS, MRR_MARGIN, RECALL_MARGIN, mrr, recall
from scripts.measure_calendar_stats import percentile

FULL = "onnx/model.onnx"
CANDIDATES = (
    FULL,
    "onnx/model_int8.onnx",
    "onnx/model_quantized.onnx",
    "onnx/model_uint8.onnx",
)
LONGEST = 40
LEAN = {"session.disable_prepacking": "1"}


def fetch(directory: Path) -> None:
    with hub_files.client() as client:
        tree = fetch_model.tree(client, "") | fetch_model.tree(client, "onnx")
        tree |= fetch_model.tree(client, str(Path(model.POOLING).parent))
        for name, want in sorted(tree.items()):
            if name.startswith("onnx/"):
                print(f"{name}: {want.size / 1_000_000:.0f} MB, {want.sha256 or want.blob}")
        seen: dict[str | None, str] = {}
        for name in (*CANDIDATES, model.TOKENIZER, model.POOLING):
            if name not in tree:
                print(f"{name}: not in the revision")
                continue
            want = tree[name]
            if want.sha256 is not None and want.sha256 in seen:
                print(f"{name}: the same file as {seen[want.sha256]}")
            else:
                seen[want.sha256] = name
                hub_files.fetch_file(client, fetch_model.SOURCE, want, directory)


def opened(directory: Path, name: str, *, lean: bool) -> embedder.OnnxEmbedder:
    """The app's own embedder on another file of the same model."""
    runtime, tokenizers, numpy = (
        import_module(name) for name in ("onnxruntime", "tokenizers", "numpy")
    )

    def options() -> Any:
        made = runtime.SessionOptions()
        if lean:
            made.enable_mem_pattern = False
            for key, value in LEAN.items():
                made.add_session_config_entry(key, value)
        return made

    model.ONNX = name
    return embedder.OnnxEmbedder(
        directory,
        SimpleNamespace(SessionOptions=options, InferenceSession=runtime.InferenceSession),
        tokenizers,
        numpy,
        intra_op=embedder.threads("all", embedder.cores()),
    )


def peak_mib() -> float:
    """The peak since the last call (`clear_refs` starts it anew)."""
    status = Path("/proc/self/status").read_text()
    (line,) = [part for part in status.splitlines() if part.startswith("VmHWM")]
    Path("/proc/self/clear_refs").write_text("5")
    return int(line.split()[1]) / 1024


def in_batches(model: embedder.Embedder, texts: list[str], size: int) -> list[list[float]]:
    vectors: list[list[float]] = [[] for _ in texts]
    for places in embedder.by_length(texts, size):
        part = model.embed([texts[i] for i in places], query=False)
        for i, vector in zip(places, part, strict=True):
            vectors[i] = vector
    return vectors


def quality(directory: Path, name: str, batch: int, out: Path) -> None:
    found = opened(directory, name, lean=False)
    chunks = dataset.chunks(dataset.sources())
    found.embed(["warm"], query=True)
    times, queries = timed(found, [pair.question for pair in dataset.pairs()])
    began = time.monotonic()
    passages = in_batches(found, [chunk.text for chunk in chunks], batch)
    seconds = time.monotonic() - began
    print(
        f"{name}, batch {batch}: query p50 {percentile(times, 0.5):.0f} ms, "
        f"p95 {percentile(times, 0.95):.0f} ms; {len(chunks)} chunks in {seconds:.0f} s "
        f"({len(chunks) / seconds:.1f} a second)"
    )
    result = {"name": f"{name} batch {batch}", "queries": queries, "passages": passages}
    out.write_text(json.dumps(result), encoding="utf-8")


def memory(directory: Path, name: str, batch: int, *, lean: bool) -> None:
    texts = [chunk.text for chunk in dataset.chunks(dataset.sources())]
    longest = sorted(texts, key=len, reverse=True)[:LONGEST]
    before = resident_mib()
    peak_mib()
    began = time.monotonic()
    found = opened(directory, name, lean=lean)
    took, loading, held = time.monotonic() - began, peak_mib(), resident_mib()
    with ThreadPoolExecutor(SLOTS) as pool:
        list(pool.map(lambda q: found.embed([q], query=True), long_queries(texts)))
    asking = peak_mib()
    began = time.monotonic()
    in_batches(found, longest, batch)
    seconds = time.monotonic() - began
    indexing = peak_mib()
    print(
        f"{name}, batch {batch}, {'lean' if lean else 'plain'}: before {before:.0f} MiB; peak "
        f"loading {loading:.0f} ({took:.1f} s), {SLOTS} long queries {asking:.0f}, indexing "
        f"{indexing:.0f} ({seconds:.1f} s); held {held:.0f}, at the end {resident_mib():.0f} MiB"
    )


def ranks(
    pairs: Sequence[dataset.Pair],
    questions: Sequence[Sequence[float]],
    owners: Sequence[str],
    passages: Sequence[Sequence[float]],
) -> list[int | None]:
    """Per question the place of its first answering source, sources by their best chunk."""
    np = import_module("numpy")
    alike = np.array(questions) @ np.array(passages).T
    found: list[int | None] = []
    for pair, row in zip(pairs, alike, strict=True):
        order = dict.fromkeys(owners[int(i)] for i in np.argsort(-row, kind="stable"))
        places = [at for at, owner in enumerate(order, start=1) if owner in pair.relevant]
        found.append(places[0] if places else None)
    return found


def good_enough(full: Sequence[int | None], other: Sequence[int | None]) -> bool:
    return (
        recall(full) - recall(other) <= RECALL_MARGIN + 1e-9
        and mrr(full) - mrr(other) <= MRR_MARGIN + 1e-9
    )


def at_floors(
    pairs: Sequence[dataset.Pair],
    questions: Sequence[Sequence[float]],
    owners: Sequence[str],
    passages: Sequence[Sequence[float]],
) -> str:
    of: dict[str, list[Sequence[float]]] = {}
    for owner, vector in zip(owners, passages, strict=True):
        of.setdefault(owner, []).append(vector)
    alike, others = [], []
    for n, (pair, vector) in enumerate(zip(pairs, questions, strict=True)):
        alike.append(best_alike(vector, [c for s in pair.relevant for c in of[s]]))
        another = pairs[(n + len(pairs) // 2) % len(pairs)]
        if not set(another.relevant) & set(pair.relevant):
            others.append(best_alike(vector, [c for s in another.relevant for c in of[s]]))
    said = []
    for who, floor, _lost, _noise in TARGETS:
        lost, noise = shares(floor, alike, others)
        said.append(f"{who} ({floor}): lost {lost:.1%}, noise {noise:.1%}")
    return "; ".join(said)


def judge(paths: Sequence[Path]) -> None:
    pairs = dataset.pairs()
    owners = [chunk.source_id for chunk in dataset.chunks(dataset.sources())]
    full: dict[str, Any] | None = None
    base: list[int | None] = []
    for path in paths:
        run = json.loads(path.read_text(encoding="utf-8"))
        found = ranks(pairs, run["queries"], owners, run["passages"])
        if full is None:
            full, base = run, found
        cosines = [
            sum(a * b for a, b in zip(mine, theirs, strict=True))
            for kind in ("queries", "passages")
            for mine, theirs in zip(run[kind], full[kind], strict=True)
        ]
        verdict = "GOOD ENOUGH" if good_enough(base, found) else "WORSE"
        print(f"{run['name']}: recall@10 {recall(found):.1%}, MRR {mrr(found):.3f}, {verdict}")
        for kind in KINDS:
            of = [r for r, p in zip(found, pairs, strict=True) if p.kind == kind]
            print(f"  {kind} ({len(of)}): recall@10 {recall(of):.1%}, MRR {mrr(of):.3f}")
        mean = sum(cosines) / len(cosines)
        print(f"  cosine to fp32: lowest {min(cosines):.4f}, mean {mean:.4f}")
        print("  " + at_floors(pairs, run["queries"], owners, run["passages"]))


def main(argv: list[str]) -> int:
    match argv:
        case ["fetch", directory]:
            fetch(Path(directory))
        case ["quality", directory, name, batch, out]:
            quality(Path(directory), name, int(batch), Path(out))
        case ["memory", directory, name, batch, "plain" | "lean" as how]:
            memory(Path(directory), name, int(batch), lean=how == "lean")
        case ["judge", *paths] if paths:
            judge([Path(path) for path in paths])
        case _:
            print(__doc__, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
