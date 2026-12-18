"""Measure the embedding and reranking candidates of plan M5 rest (Task 10).

    cd backend
    HERD_MEASURE_DATABASE_URL=postgresql://herd:…@localhost/herd_embedding_measure \\
      /tmp/embed-venv/bin/python -m scripts.embedding_eval.measure <command> …

Commands:
    fetch NAME                  download a candidate at its revision, note commit,
                                licence, training data, files and size
    run NAME --run K            one run of an embedder: a child on 4 and one on 1
                                core embed queries and chunks; full text, vector and
                                hybrid ranks for every pair; timings and memory
    rerank NAME --base EMBEDDER --run K
                                one run of a reranker on the first 50 of EMBEDDER's
                                hybrid list (run K of EMBEDDER must exist)

Results go to `results/` beside this file (JSON, committed); vectors and child tasks
to `--work` (default /tmp/embedding-eval). `--dry-run` measures a hashing stand-in to
prove the pipeline; its files say so and `report.py` refuses them.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from scripts.embedding_eval import dataset, search
from scripts.embedding_eval.models import thread_env

HERE = Path(__file__).resolve().parent
CANDIDATES = HERE / "data" / "candidates.json"
RESULTS = HERE / "results"
BACKEND = HERE.parents[1]
RERANK_DEPTH = 50
WORK = Path(tempfile.gettempdir()) / "embedding-eval"
DRY = "dry-run"
DRY_ENTRY = {
    "library": DRY,
    "query_prefix": "",
    "document_template": "{text}",
    "trust_remote_code": False,
}
_TORCH_IGNORE = ["onnx/*", "openvino/*", "*.gguf", "*.onnx", "*.bin", "*.h5", "*.msgpack"]


def _entry(kind: str, name: str, dry_run: bool) -> dict[str, Any]:
    if dry_run:
        return dict(DRY_ENTRY)
    entries: dict[str, dict[str, Any]] = json.loads(CANDIDATES.read_text())[kind]
    if name not in entries:
        raise SystemExit(f"unknown {kind[:-1]} {name!r}: one of {', '.join(entries)}")
    return entries[name]


def _write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")


def _now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


def _patterns(entry: dict[str, Any], info: Any) -> dict[str, list[str]]:
    if entry.get("backend") == "onnx":
        if not entry.get("onnx_file"):
            names = [s.rfilename for s in info.siblings or [] if s.rfilename.endswith(".onnx")]
            raise SystemExit(f"set onnx_file from the model card first; the repository has {names}")
        file = entry["onnx_file"]
        return {
            "allow_patterns": [
                "*.json",
                "*.txt",
                "*.model",
                "README.md",
                "tokenizer*",
                "1_Pooling/*",
                file,
                f"{file}_data",
            ]
        }
    return {"ignore_patterns": _TORCH_IGNORE}


def _files(path: Path) -> list[dict[str, Any]]:
    found = []
    for item in sorted(path.rglob("*")):
        if item.is_file():
            found.append(
                {"path": str(item.relative_to(path)), "bytes": item.resolve().stat().st_size}
            )
    return found


def fetch(kind: str, name: str) -> dict[str, Any]:
    entry = _entry(kind, name, False)
    hub = importlib.import_module("huggingface_hub")
    info = hub.HfApi().model_info(entry["repo"], revision=entry["revision"] or "main")
    path = Path(hub.snapshot_download(entry["repo"], revision=info.sha, **_patterns(entry, info)))
    card = info.card_data.to_dict() if info.card_data else {}
    files = _files(path)
    weights = [f for f in files if f["path"] != "README.md"]
    found = {
        "name": name,
        "kind": kind,
        "repo": entry["repo"],
        "revision": info.sha,
        "licence": card.get("license"),
        "licence_name": card.get("license_name"),
        "datasets": card.get("datasets"),
        "base_model": card.get("base_model"),
        "language": card.get("language"),
        "gated": getattr(info, "gated", None),
        "entry": entry,
        "path": str(path),
        "files": files,
        "disk_bytes": sum(f["bytes"] for f in weights),
        "card": str(path / "README.md") if (path / "README.md").exists() else None,
        "fetched_at": _now(),
    }
    _write(RESULTS / "models" / f"{name}.json", found)
    _warm_up(kind, name, entry, path)
    return found


def _child(
    kind: str, task: dict[str, Any], cores: int, out: Path, dry_run: bool, *, offline: bool = True
) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    (out / "task.json").write_text(json.dumps(task, ensure_ascii=False))
    env = thread_env(cores)
    if not offline:
        env.pop("HF_HUB_OFFLINE")
    command = [sys.executable, "-m", "scripts.embedding_eval.models", kind]
    command += ["--task", str(out / "task.json"), "--cores", str(cores), "--out", str(out)]
    if dry_run:
        command.append("--dry-run")
    subprocess.run(command, cwd=BACKEND, env=env, check=True)  # noqa: S603 - this interpreter, fixed arguments
    found: dict[str, Any] = json.loads((out / "result.json").read_text())
    return found


def _warm_up(kind: str, name: str, entry: dict[str, Any], path: Path) -> None:
    """Load once online, so code a model fetches at load time is in the cache."""
    out = WORK / "warm-up" / name
    if kind == "embedders":
        task = {
            "entry": entry,
            "path": str(path),
            "queries": ["Probe"],
            "chunks": [{"title": "T", "text": "Probe"}],
        }
        _child("embed", task, 4, out, False, offline=False)
    else:
        task = {
            "entry": entry,
            "path": str(path),
            "items": [{"query": "Probe", "passages": ["Probe"]}],
        }
        _child("rerank", task, 4, out, False, offline=False)


def _model(
    kind: str, name: str, entry: dict[str, Any], dry_run: bool, unchecked: bool
) -> dict[str, Any]:
    if dry_run:
        return {"name": DRY, "revision": None, "path": ""}
    if not entry.get("card_checked") and not unchecked:
        raise SystemExit(f"{name}: read the model card, set the prefixes and card_checked first")
    known = RESULTS / "models" / f"{name}.json"
    if not known.exists():
        raise SystemExit(f"{name}: fetch it first")
    model: dict[str, Any] = json.loads(known.read_text())
    if entry.get("revision") and entry["revision"] != model["revision"]:
        raise SystemExit(
            f"{name}: fetched {model['revision']}, candidates.json pins {entry['revision']}"
        )
    if model["entry"] != entry:
        raise SystemExit(f"{name}: candidates.json changed since the fetch; fetch it again")
    return model


def _agreement(a: Any, b: Any) -> float:
    np = importlib.import_module("numpy")
    return float(np.min(np.sum(a * b, axis=1)))


def run(
    name: str, number: int, work: Path, dry_run: bool, unchecked: bool, own_database: bool
) -> Path:
    np = importlib.import_module("numpy")
    entry = _entry("embedders", name, dry_run)
    model = _model("embedders", name, entry, dry_run, unchecked)
    label = DRY if dry_run else name
    sources = dataset.sources()
    chunks = dataset.chunks(sources)
    pairs = dataset.pairs()
    titles = {s.id: s.title for s in sources}
    task = {
        "entry": entry,
        "path": model["path"],
        "queries": [p.question for p in pairs],
        "chunks": [{"title": titles[c.source_id], "text": c.text} for c in chunks],
    }
    base = work / label / f"run{number}"
    order = (4, 1) if number % 2 else (1, 4)
    children = {
        cores: _child("embed", task, cores, base / f"cores{cores}", dry_run) for cores in order
    }
    vectors = {cores: np.load(base / f"cores{cores}" / "chunks.npy") for cores in order}
    queries = np.load(base / "cores4" / "queries.npy")
    url = search.database_url()
    search.refuse_foreign(url, own_database)
    connection = search.connect(url)
    search.load_sources(connection, sources)
    table = search.load_chunks(connection, label, chunks, vectors[4])
    chunk_sources = [c.source_id for c in chunks]
    texts = {(c.source_id, c.ordinal): c.text for c in chunks}
    ranked, items = [], []
    for pair, query in zip(pairs, queries, strict=True):
        found = search.full_text(connection, pair.question)
        near = search.nearest(connection, table, query)
        exact = search.nearest_exact(chunk_sources, vectors[4], query)
        hybrid = search.rrf(search.positions(found), near.ranks)
        exact_hybrid = search.rrf(search.positions(found), exact)
        ranked.append(
            {
                "id": pair.id,
                "kind": pair.kind,
                "full_text_hits": len(found),
                "ranks": {
                    "full_text": search.first_relevant(found, pair.relevant),
                    "vector": search.first_relevant(near.sources, pair.relevant),
                    "vector_exact": search.first_relevant(
                        sorted(exact, key=exact.__getitem__), pair.relevant
                    ),
                    "hybrid": search.first_relevant(hybrid, pair.relevant),
                    "hybrid_exact": search.first_relevant(exact_hybrid, pair.relevant),
                },
            }
        )
        top = hybrid[:RERANK_DEPTH]
        ordinals = dict(near.best_ordinal)
        ordinals.update(
            search.best_chunks(
                connection, table, pair.question, [s for s in top if s not in ordinals]
            )
        )
        items.append(
            {
                "id": pair.id,
                "query": pair.question,
                "sources": top,
                "hybrid_rank": search.first_relevant(hybrid, pair.relevant),
                "passages": [f"{titles[s]}\n\n{texts[(s, ordinals.get(s, 0))]}" for s in top],
            }
        )
    connection.close()
    _write(work / label / "hybrid50.json", items)
    result = {
        "name": label,
        "run": number,
        "dry_run": dry_run,
        "revision": model["revision"],
        "measured_at": _now(),
        "cpu_count": os.cpu_count(),
        "machine": {
            "system": platform.system(),
            "processor": platform.processor(),
            "python": platform.python_version(),
        },
        "dataset": {
            "sources": len(sources),
            "chunks": len(chunks),
            "pairs": len(pairs),
            "docs_rev": dataset.DOCS_REV,
        },
        "children": {str(cores): found for cores, found in children.items()},
        "vectors_agree_min_cosine": _agreement(vectors[1], vectors[4]),
        "pairs": ranked,
    }
    path = RESULTS / "runs" / f"{label}-run{number}.json"
    _write(path, result)
    return path


def rerank(
    name: str, base_name: str, number: int, work: Path, dry_run: bool, unchecked: bool, sample: int
) -> Path:
    entry = _entry("rerankers", name, dry_run)
    model = _model("rerankers", name, entry, dry_run, unchecked)
    label = DRY if dry_run else name
    items = json.loads((work / base_name / "hybrid50.json").read_text())
    pairs = {p.id: p for p in dataset.pairs()}
    out = work / f"rerank-{label}-on-{base_name}" / f"run{number}"
    tasks = {
        4: {"entry": entry, "path": model["path"], "items": items},
        1: {"entry": entry, "path": model["path"], "items": items[:sample] if sample else items},
    }
    order = (4, 1) if number % 2 else (1, 4)
    children = {
        cores: _child("rerank", tasks[cores], cores, out / f"cores{cores}", dry_run)
        for cores in order
    }
    drift = max(
        (
            abs(a - b)
            for one, four in zip(children[1]["scores"], children[4]["scores"], strict=False)
            for a, b in zip(one, four, strict=True)
        ),
        default=0.0,
    )
    ranked = []
    for item, scores in zip(items, children[4]["scores"], strict=True):
        order_ = sorted(range(len(scores)), key=lambda i: -scores[i])
        reordered = [item["sources"][i] for i in order_]
        rank = search.first_relevant(reordered, pairs[item["id"]].relevant)
        if rank is None and item["hybrid_rank"] is not None and item["hybrid_rank"] > RERANK_DEPTH:
            rank = item["hybrid_rank"]
        ranked.append(
            {
                "id": item["id"],
                "kind": pairs[item["id"]].kind,
                "rank": rank,
                "hybrid_rank": item["hybrid_rank"],
            }
        )
    for found in children.values():
        found.pop("scores")
    result = {
        "name": label,
        "base": base_name,
        "run": number,
        "dry_run": dry_run,
        "revision": model["revision"],
        "measured_at": _now(),
        "depth": RERANK_DEPTH,
        "sample_on_one_core": sample or len(items),
        "children": {str(cores): found for cores, found in children.items()},
        "scores_drift_one_vs_four_cores": drift,
        "pairs": ranked,
    }
    path = RESULTS / "rerank" / f"{label}-on-{base_name}-run{number}.json"
    _write(path, result)
    return path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="measure")
    parser.add_argument("command", choices=("fetch", "run", "rerank"))
    parser.add_argument("name", help="a key of candidates.json, or anything with --dry-run")
    parser.add_argument(
        "--kind", choices=("embedders", "rerankers"), default="embedders", help="for fetch"
    )
    parser.add_argument("--run", type=int, default=1)
    parser.add_argument("--base", help="the embedder whose hybrid list a reranker reorders")
    parser.add_argument(
        "--sample-one-core",
        type=int,
        default=0,
        help="rerank only the first N questions on one core",
    )
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--unchecked",
        action="store_true",
        help="measure before the card was read (never for the document)",
    )
    parser.add_argument("--own-database", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "fetch":
        print(json.dumps(fetch(args.kind, args.name), indent=1))
    elif args.command == "run":
        print(run(args.name, args.run, args.work, args.dry_run, args.unchecked, args.own_database))
    else:
        if not args.base:
            raise SystemExit("rerank needs --base")
        print(
            rerank(
                args.name,
                args.base,
                args.run,
                args.work,
                args.dry_run,
                args.unchecked,
                args.sample_one_core,
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
