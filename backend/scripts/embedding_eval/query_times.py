"""What the search's own part of the real model costs (plan M5 rest, task 12): the time
to turn a question into its vector, the memory of a process that holds the model, and
how alike questions and their answers are, against the floor below which the search
takes a chunk for no answer (`hybrid.MIN_SIMILARITY`).

    python -m scripts.embedding_eval.query_times MODEL_DIR

One question at a time, as a search does. The targets were fixed before the first run:
p95 within the time a search waits (`near.WAIT`), at most `MAX_BELOW` of the questions
whose best answering chunk lies below the floor; exit 1 on a miss. Used by
`.github/workflows/models.yml`; nobody has run it elsewhere yet."""

import resource
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from app.modules.search import embedder
from app.modules.search.hybrid import MIN_SIMILARITY
from app.modules.search.near import WAIT
from scripts.embedding_eval import dataset
from scripts.measure_calendar_stats import percentile

MAX_BELOW = 0.05


def resident_mib() -> float:
    status = Path("/proc/self/status").read_text()
    (line,) = [part for part in status.splitlines() if part.startswith("VmRSS")]
    return int(line.split()[1]) / 1024


def best_alike(question: Sequence[float], chunks: Sequence[Sequence[float]]) -> float:
    """The vectors have length 1: their product is the cosine."""
    return max(sum(a * b for a, b in zip(question, chunk, strict=True)) for chunk in chunks)


def misses(times_ms: Sequence[float], alike: Sequence[float]) -> list[str]:
    found = []
    if (p95 := percentile(times_ms, 0.95)) > WAIT * 1000:
        found.append(f"p95 {p95:.0f} ms, a search waits {WAIT * 1000:.0f} ms")
    below = sum(value < MIN_SIMILARITY for value in alike) / len(alike)
    if below > MAX_BELOW:
        found.append(f"{below:.1%} of the answers below {MIN_SIMILARITY}, at most {MAX_BELOW:.0%}")
    return found


def main() -> int:
    directory = Path(sys.argv[1])
    before = resident_mib()
    began = time.perf_counter()
    model = embedder.load(directory)
    if model is None:
        raise SystemExit(f"no usable model in {directory}: {embedder.problem(directory)}")
    loading, held = time.perf_counter() - began, resident_mib()
    pairs = dataset.pairs()
    model.embed([pairs[0].question], query=True)  # warm
    times, questions = [], []
    for pair in pairs:
        began = time.perf_counter()
        (vector,) = model.embed([pair.question], query=True)
        times.append((time.perf_counter() - began) * 1000)
        questions.append(vector)
    after = resident_mib()
    wanted = {source for pair in pairs for source in pair.relevant}
    chunks: dict[str, list[list[float]]] = {}
    for chunk in dataset.chunks(dataset.sources()):
        if chunk.source_id in wanted:
            chunks.setdefault(chunk.source_id, []).extend(model.embed([chunk.text], query=False))
    alike, others = [], []
    for n, (pair, vector) in enumerate(zip(pairs, questions, strict=True)):
        alike.append(best_alike(vector, [c for s in pair.relevant for c in chunks[s]]))
        another = pairs[(n + len(pairs) // 2) % len(pairs)]
        if not set(another.relevant) & set(pair.relevant):
            others.append(best_alike(vector, [c for s in another.relevant for c in chunks[s]]))
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(f"loading {loading:.1f} s")
    print(
        f"query to vector ({len(times)} questions): p50 {percentile(times, 0.5):.0f} ms, "
        f"p95 {percentile(times, 0.95):.0f} ms, max {max(times):.0f} ms"
    )
    print(
        f"resident memory: before {before:.0f} MiB, model loaded {held:.0f} MiB, after the "
        f"questions {after:.0f} MiB; peak with chunks one by one {peak:.0f} MiB"
    )
    for name, values in (("answering chunks", alike), ("another question's", others)):
        spread = ", ".join(f"p{q:.0%} {percentile(values, q):.3f}" for q in (0.05, 0.5, 0.95))
        below = sum(v < MIN_SIMILARITY for v in values) / len(values)
        print(f"cosine, {name}: {spread}; below {MIN_SIMILARITY}: {below:.1%}")
    for miss in (missed := misses(times, alike)):
        print("missed:", miss)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
