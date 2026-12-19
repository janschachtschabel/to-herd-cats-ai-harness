"""Judge the measured runs by the rules fixed beforehand (plan M5 rest, decision 14).

    cd backend && python -m scripts.embedding_eval.report > /tmp/report.md

Reads `results/models/*.json`, `results/runs/*.json` and `results/rerank/*.json` and
prints Markdown tables: quality (Recall@10 and MRR@10 for hybrid, full text and vector,
the range over the runs), hybrid by kind of question, cost, licences, the rule's verdict
and the rerankers against F5. Dry runs are refused.

Definitions (fixed before the measurement, `README.md`):
- Recall@10: the share of questions with at least one relevant source among the first 10.
- MRR@10: the mean of 1/rank of the first relevant source, 0 beyond rank 10.
- Decision 14: the static model if its hybrid Recall@10 is at most 3 points and its MRR
  at most 0.03 below the best candidate's; else the smallest candidate (parameters) for
  which the same holds, on a tie the one with less memory in an API process; else the
  best candidate under 600M parameters. Only Apache-2.0 or MIT weights count; "the best"
  is the best of all of them, the smallest and the fallback only under 600M parameters.
- F5: a reranker is offered when it raises hybrid Recall@10 by at least 5 points or MRR
  by at least 0.05, and its p95 for one question (50 passages) on 4 cores is under 500 ms.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
MODES = ("hybrid", "full_text", "vector", "vector_exact", "hybrid_exact")
KINDS = ("paraphrase", "synonym", "typo", "english", "term")
LICENCES = {"apache-2.0", "mit"}
RECALL_MARGIN = 0.03
MRR_MARGIN = 0.03
SIZE_LIMIT = 600_000_000
RERANK_GAIN = 0.05
RERANK_P95_SECONDS = 0.5
BOOTSTRAP = 2000


def recall(ranks: Sequence[int | None]) -> float:
    return sum(1 for r in ranks if r is not None and r <= 10) / len(ranks)


def mrr(ranks: Sequence[int | None]) -> float:
    return sum(1.0 / r for r in ranks if r is not None and r <= 10) / len(ranks)


def quantile(values: Sequence[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(q * (len(ordered) - 1)))]


def span(values: Sequence[float], fmt: str = "{:.3f}") -> str:
    low, high = min(values), max(values)
    if fmt.format(low) == fmt.format(high):
        return fmt.format(low)
    return f"{fmt.format(low)}–{fmt.format(high)}"


def _load(folder: str, allow_dry: bool) -> list[dict[str, Any]]:
    found = []
    for path in sorted((RESULTS / folder).glob("*.json")):
        data: dict[str, Any] = json.loads(path.read_text())
        if data.get("dry_run") and not allow_dry:
            continue
        found.append(data)
    return found


def _models() -> dict[str, dict[str, Any]]:
    return {
        path.stem: json.loads(path.read_text())
        for path in sorted((RESULTS / "models").glob("*.json"))
    }


def _by_name(runs: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for data in runs:
        grouped[data["name"]].append(data)
    return grouped


def _ranks(data: dict[str, Any], mode: str, kind: str | None = None) -> list[int | None]:
    return [p["ranks"][mode] for p in data["pairs"] if kind is None or p["kind"] == kind]


def _borrow_parameters(rows: dict[str, dict[str, Any]]) -> None:
    """An ONNX variant counts no parameters itself: it has its repository's."""
    for row in rows.values():
        if row["parameters"]:
            continue
        repo = row["model"].get("repo")
        for other in rows.values():
            if other["parameters"] and repo and other["model"].get("repo") == repo:
                row["parameters"] = other["parameters"]


def summary(
    grouped: dict[str, list[dict[str, Any]]], models: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for name, runs in grouped.items():
        one = [r["children"]["1"] for r in runs]
        four = [r["children"]["4"] for r in runs]
        rows[name] = {
            "runs": len(runs),
            "recall": {m: [recall(_ranks(r, m)) for r in runs] for m in MODES},
            "mrr": {m: [mrr(_ranks(r, m)) for r in runs] for m in MODES},
            "parameters": max(int(r["children"]["4"]["parameters"]) for r in runs),
            "dimension": four[0]["dimension"],
            "chunks_per_second_1": [c["chunks"] / c["corpus_seconds"] for c in one],
            "chunks_per_second_4": [c["chunks"] / c["corpus_seconds"] for c in four],
            "query_p50_ms_1": [1000 * quantile(c["query_seconds"], 0.5) for c in one],
            "query_p95_ms_1": [1000 * quantile(c["query_seconds"], 0.95) for c in one],
            "query_p50_ms_4": [1000 * quantile(c["query_seconds"], 0.5) for c in four],
            "query_p95_ms_4": [1000 * quantile(c["query_seconds"], 0.95) for c in four],
            "api_mib": [c["peak_kib_after_queries"] / 1024 for c in one],
            "worker_mib": [c["peak_kib_after_corpus"] / 1024 for c in four],
            "cold_start_s": [c["cold_start_seconds"] for c in four],
            "agree": min(r["vectors_agree_min_cosine"] for r in runs),
            "model": models.get(name, {}),
        }
    _borrow_parameters(rows)
    return rows


def _mean(values: Sequence[float]) -> float:
    return statistics.fmean(values)


def verdict(rows: dict[str, dict[str, Any]]) -> tuple[str | None, list[str]]:
    """Decision 14 over the eligible candidates; returns the choice and its reasons."""
    notes = []
    eligible = {}
    for name, row in rows.items():
        licence = str(row["model"].get("licence") or "").lower()
        if licence in LICENCES:
            eligible[name] = row
        else:
            notes.append(f"`{name}` excluded: licence {licence or 'unknown'}")
    if not eligible:
        return None, [*notes, "no eligible candidate"]

    def quality(name: str) -> tuple[float, float]:
        row = eligible[name]
        return _mean(row["recall"]["hybrid"]), _mean(row["mrr"]["hybrid"])

    best = max(eligible, key=quality)
    best_recall, best_mrr = quality(best)
    notes.append(f"best hybrid: `{best}` (Recall@10 {best_recall:.3f}, MRR {best_mrr:.3f})")

    def close(name: str) -> bool:
        r, m = quality(name)
        return r >= best_recall - RECALL_MARGIN - 1e-12 and m >= best_mrr - MRR_MARGIN - 1e-12

    static = [n for n, row in eligible.items() if row["model"].get("entry", {}).get("static")]
    for name in static:
        if close(name):
            return name, [*notes, f"static `{name}` within 3 points and 0.03 of the best"]
        notes.append(f"static `{name}` not within the margins")
    small = [n for n in eligible if 0 < eligible[n]["parameters"] < SIZE_LIMIT]
    passing = [n for n in small if close(n)]
    if passing:
        choice = min(
            passing, key=lambda n: (eligible[n]["parameters"], _mean(eligible[n]["api_mib"]))
        )
        return choice, [*notes, f"smallest within the margins: `{choice}`"]
    if not small:
        return None, [*notes, "no candidate under 600M parameters"]
    choice = max(small, key=quality)
    return choice, [*notes, f"best under 600M parameters: `{choice}`"]


def bootstrap(a: Sequence[int | None], b: Sequence[int | None], metric: Any) -> tuple[float, float]:
    """95% interval of metric(a) − metric(b) over questions drawn again (seed 0)."""
    rng = random.Random(0)  # noqa: S311 - the same draws every time, no secret
    n = len(a)
    found = []
    for _ in range(BOOTSTRAP):
        picks = [rng.randrange(n) for _ in range(n)]
        found.append(metric([a[i] for i in picks]) - metric([b[i] for i in picks]))
    return quantile(found, 0.025), quantile(found, 0.975)


def _row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _head(*names: str) -> list[str]:
    return [_row(names), _row(["---"] * len(names))]


def _quality_table(rows: dict[str, dict[str, Any]]) -> list[str]:
    lines = _head(
        "Modell",
        "Hybrid R@10",
        "Hybrid MRR",
        "Volltext R@10",
        "Volltext MRR",
        "Vektor R@10",
        "Vektor MRR",
        "Vektor exakt R@10",
    )
    for name, row in rows.items():
        r, m = row["recall"], row["mrr"]
        cells = [r["hybrid"], m["hybrid"], r["full_text"], m["full_text"], r["vector"]]
        cells += [m["vector"], r["vector_exact"]]
        lines.append(_row([f"`{name}`", *(span(c) for c in cells)]))
    return lines


def _kind_table(grouped: dict[str, list[dict[str, Any]]]) -> list[str]:
    lines = _head("Modell", *KINDS)
    for name, runs in grouped.items():
        cells = [span([recall(_ranks(r, "hybrid", k)) for r in runs], "{:.2f}") for k in KINDS]
        lines.append(_row([f"`{name}`", *cells]))
    return lines


def _pair(low: Sequence[float], high: Sequence[float], fmt: str) -> str:
    return f"{span(low, fmt)} / {span(high, fmt)}"


def _cost_table(rows: dict[str, dict[str, Any]]) -> list[str]:
    lines = _head(
        "Modell",
        "Parameter",
        "Dim.",
        "Abschn./s 1 Kern",
        "Abschn./s 4 Kerne",
        "Abfrage p50/p95 ms 1 Kern",
        "Abfrage p50/p95 ms 4 Kerne",
        "RAM API MiB",
        "RAM Worker MiB",
        "Kaltstart s",
        "Platte MiB",
    )
    for name, row in rows.items():
        disk = row["model"].get("disk_bytes")
        cells = [
            f"`{name}`",
            f"{row['parameters'] / 1e6:.0f}M",
            str(row["dimension"]),
            span(row["chunks_per_second_1"], "{:.1f}"),
            span(row["chunks_per_second_4"], "{:.1f}"),
            _pair(row["query_p50_ms_1"], row["query_p95_ms_1"], "{:.1f}"),
            _pair(row["query_p50_ms_4"], row["query_p95_ms_4"], "{:.1f}"),
            span(row["api_mib"], "{:.0f}"),
            span(row["worker_mib"], "{:.0f}"),
            span(row["cold_start_s"], "{:.1f}"),
            f"{disk / 2**20:.0f}" if disk else "–",
        ]
        lines.append(_row(cells))
    return lines


def _model_table(models: dict[str, dict[str, Any]]) -> list[str]:
    lines = _head(
        "Name", "Repository", "Revision", "Lizenz", "Trainingsdaten (Card)", "Remote-Code"
    )
    for name, m in models.items():
        remote = "ja" if m["entry"].get("trust_remote_code") else "nein"
        data = ", ".join(m.get("datasets") or []) or "–"
        cells = [f"`{name}`", f"`{m['repo']}`", f"`{str(m['revision'])[:12]}`"]
        lines.append(_row([*cells, str(m.get("licence")), data, remote]))
    return lines


def _seconds(runs: list[dict[str, Any]], cores: str, q: float) -> list[float]:
    return [1000 * quantile(r["children"][cores]["query_seconds"], q) for r in runs]


def _rerank_lines(
    reranks: list[dict[str, Any]], grouped: dict[str, list[dict[str, Any]]]
) -> list[str]:
    lines = _head(
        "Reranker",
        "auf",
        "R@10 vorher → nachher",
        "MRR vorher → nachher",
        "ms/Abfrage p50/p95 1 Kern",
        "ms/Abfrage p50/p95 4 Kerne",
        "F5",
    )
    by_pair: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for data in reranks:
        by_pair[(data["name"], data["base"])].append(data)
    for (name, base), runs in by_pair.items():
        before = grouped.get(base, [])
        if not before:
            continue
        r0 = [recall(_ranks(r, "hybrid")) for r in before]
        m0 = [mrr(_ranks(r, "hybrid")) for r in before]
        r1 = [recall([p["rank"] for p in r["pairs"]]) for r in runs]
        m1 = [mrr([p["rank"] for p in r["pairs"]]) for r in runs]
        gain = _mean(r1) - _mean(r0) >= RERANK_GAIN or _mean(m1) - _mean(m0) >= RERANK_GAIN
        fast = max(_seconds(runs, "4", 0.95)) < RERANK_P95_SECONDS * 1000
        judged = "erfüllt" if gain and fast else "nicht erfüllt"
        why = f"Gewinn {'ja' if gain else 'nein'}, schnell genug {'ja' if fast else 'nein'}"
        cells = [
            f"`{name}`",
            f"`{base}`",
            f"{span(r0)} → {span(r1)}",
            f"{span(m0)} → {span(m1)}",
            _pair(_seconds(runs, "1", 0.5), _seconds(runs, "1", 0.95), "{:.0f}"),
            _pair(_seconds(runs, "4", 0.5), _seconds(runs, "4", 0.95), "{:.0f}"),
            f"{judged} ({why})",
        ]
        lines.append(_row(cells))
    return lines


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="report")
    parser.add_argument("--allow-dry-run", action="store_true", help="only to test this script")
    args = parser.parse_args(argv)
    grouped = _by_name(_load("runs", args.allow_dry_run))
    if not grouped:
        raise SystemExit("no runs measured yet")
    models = _models()
    rows = summary(grouped, models)
    out = ["## Qualität (Spanne über die Läufe)", "", *_quality_table(rows), ""]
    out += ["## Hybrid, Recall@10 je Art der Frage", "", *_kind_table(grouped), ""]
    out += ["## Kosten (Spanne über die Läufe)", "", *_cost_table(rows), ""]
    out += ["## Modelle", "", *_model_table(models), ""]
    choice, notes = verdict(rows)
    out += [
        "## Regel aus Entscheidung 14",
        "",
        *[f"- {n}" for n in notes],
        f"- **Empfehlung: `{choice}`**",
        "",
    ]
    best = max(
        rows, key=lambda n: (_mean(rows[n]["recall"]["hybrid"]), _mean(rows[n]["mrr"]["hybrid"]))
    )
    for name in rows:
        if name != best:
            a, b = _ranks(grouped[name][0], "hybrid"), _ranks(grouped[best][0], "hybrid")
            lo, hi = bootstrap(a, b, recall)
            mlo, mhi = bootstrap(a, b, mrr)
            interval = f"R@10 95 % [{lo:+.3f}, {hi:+.3f}], MRR [{mlo:+.3f}, {mhi:+.3f}]"
            out.append(f"- `{name}` − `{best}`: {interval}")
    out += [
        "",
        "## Reranker (F5)",
        "",
        *_rerank_lines(_load("rerank", args.allow_dry_run), grouped),
    ]
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
