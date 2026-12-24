"""The judge of the search's measurement (`measure_search.py`; plan M5 rest, task 12).
The targets were fixed here before the first run:

- the combined search's p95 at most `ADDED_P95_MS` above the full text's, for each
  person, among them one who sees close to 10,000 chunks (`half`), the most the exact
  way takes;
- of the 20 chunks truly nearest, at least `RECALL_AT_20` found, on average, for each
  person, among them one who sees 5 to 10 % of the organisation (`few`);

- the exact way's plan never holds the HNSW index, the other way's always.

What the HNSW index alone would find (`index_only`) is shown, not judged: it is the
reason the code chooses the way. Pure functions; tests in
`tests/test_measure_search_report.py`."""

from statistics import mean
from typing import Any

from scripts.measure_calendar_stats import percentile

ADDED_P95_MS = 150.0
RECALL_AT_20 = 0.9
MIN_CALLS = 200
HALF = (8_000, 10_000)
FEW = (0.05, 0.10)


def added(person: dict[str, Any]) -> float:
    return percentile(person["hybrid_ms"], 0.95) - percentile(person["words_ms"], 0.95)


def misses(run: dict[str, Any]) -> list[str]:
    found = []
    for name, person in run["people"].items():
        calls = min(len(person["hybrid_ms"]), len(person["words_ms"]))
        if calls < MIN_CALLS:
            found.append(f"{name}: only {calls} calls")
        if (more := added(person)) > ADDED_P95_MS:
            found.append(f"{name}: p95 {more:.0f} ms added, at most {ADDED_P95_MS:.0f}")
        if (recall := mean(person["recall_at_20"])) < RECALL_AT_20:
            found.append(f"{name}: recall@20 {recall:.3f}, at least {RECALL_AT_20}")
        if person["index_leads"]["exact"]:
            found.append(f"{name}: the exact way's plan turned to the HNSW index")
        if "hnsw" in person["ways"] and not person["index_leads"]["hnsw"]:
            found.append(f"{name}: the HNSW way's plan left the index out")
    half, few = run["people"]["half"]["visible"], run["people"]["few"]["share"]
    if not HALF[0] <= half <= HALF[1]:
        found.append(f"half: {half} chunks visible, meant {HALF[0]} to {HALF[1]}")
    if not FEW[0] <= few <= FEW[1]:
        found.append(f"few: a share of {few:.3f}, meant {FEW[0]} to {FEW[1]}")
    return found


def render(run: dict[str, Any]) -> str:
    lines = [f"pgvector {run['pgvector']}, made-up vectors (scripts/search_stock.py)"]
    for name, person in run["people"].items():
        words, both = person["words_ms"], person["hybrid_ms"]
        lines.append(
            f"{name}: {person['visible']} chunks visible ({person['share']:.1%}), "
            f"ways {person['ways']}, "
            f"HNSW in the plan {person['index_leads']}\n"
            f"  words    p50 {percentile(words, 0.5):6.1f}  p95 {percentile(words, 0.95):6.1f} ms\n"
            f"  combined p50 {percentile(both, 0.5):6.1f}  p95 {percentile(both, 0.95):6.1f} ms  "
            f"(p95 added {added(person):.1f}, target {ADDED_P95_MS:.0f})\n"
            f"  recall@20 {mean(person['recall_at_20']):.3f} (target {RECALL_AT_20}); "
            f"the index alone {mean(person['index_only_recall_at_20']):.3f}"
        )
    return "\n".join(lines)
