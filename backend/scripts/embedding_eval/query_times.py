"""What the search's own part of the real model costs (plan M5 rest, task 12): the time
to turn a question into its vector, alone and while the same process indexes, the memory
of a process that holds the model, and how alike questions and their answers are, against
the floors below which the search takes a chunk for no answer (`hybrid.MIN_SIMILARITY`
for people, `AGENT_SIMILARITY` for agents).

    python -m scripts.embedding_eval.query_times MODEL_DIR

Judged, by targets fixed before the first run of each (exit 1 on a miss):

- one question at a time: p95 within the time a search waits (`near.WAIT`);
- at each floor both sides (review RA12-4): the share of questions whose best answering
  chunk lies below it (answers lost) and the share of questions to which another
  question's texts are alike enough (noise), at most `TARGETS`.

Printed only: both shares at every floor of `FLOORS`, to choose by; the peak of memory
with two of the longest queries at once (`near.SLOTS`, review RA12-3; the embedder alone,
the API's own memory comes on top); the times with an indexing batch always running
beside in the same session, as in role `all` and in the worker (review RA12-10). Used by
`.github/workflows/models.yml`."""

import resource
import sys
import threading
import time
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from app.modules.search import embedder
from app.modules.search.embedder import Embedder
from app.modules.search.hybrid import AGENT_SIMILARITY, MIN_SIMILARITY
from app.modules.search.near import MAX_QUERY_CHARS, SLOTS, WAIT
from scripts.embedding_eval import dataset
from scripts.measure_calendar_stats import percentile

# (whose floor, the floor, answers lost at most, noise at most). An agent loses more
# answers by meaning rather than read noise: what a run is shown counts as read.
TARGETS = (
    ("people", MIN_SIMILARITY, 0.05, 0.20),
    ("agents", AGENT_SIMILARITY, 0.15, 0.10),
)
FLOORS = tuple(n / 100 for n in range(20, 36))
BATCH = 8  # HERD_INDEX_BATCH's default
ROUNDS = 10  # of two long queries at once


def resident_mib() -> float:
    status = Path("/proc/self/status").read_text()
    (line,) = [part for part in status.splitlines() if part.startswith("VmRSS")]
    return int(line.split()[1]) / 1024


def best_alike(question: Sequence[float], chunks: Sequence[Sequence[float]]) -> float:
    """The vectors have length 1: their product is the cosine."""
    return max(sum(a * b for a, b in zip(question, chunk, strict=True)) for chunk in chunks)


def shares(floor: float, alike: Sequence[float], others: Sequence[float]) -> tuple[float, float]:
    """(answers lost, noise let through) at a floor."""
    lost = sum(value < floor for value in alike) / len(alike)
    return lost, sum(value >= floor for value in others) / len(others)


def misses(times_ms: Sequence[float], alike: Sequence[float], others: Sequence[float]) -> list[str]:
    found = []
    if (p95 := percentile(times_ms, 0.95)) > WAIT * 1000:
        found.append(f"p95 {p95:.0f} ms, a search waits {WAIT * 1000:.0f} ms")
    for who, floor, most_lost, most_noise in TARGETS:
        lost, noise = shares(floor, alike, others)
        if lost > most_lost:
            found.append(f"{who}: {lost:.1%} of the answers below {floor}, at most {most_lost:.0%}")
        if noise > most_noise:
            found.append(f"{who}: {noise:.1%} noise from {floor} on, at most {most_noise:.0%}")
    return found


def timed(model: Embedder, questions: Sequence[str]) -> tuple[list[float], list[list[float]]]:
    times, vectors = [], []
    for question in questions:
        began = time.perf_counter()
        (vector,) = model.embed([question], query=True)
        times.append((time.perf_counter() - began) * 1000)
        vectors.append(vector)
    return times, vectors


def spread(times: Sequence[float]) -> str:
    return (
        f"p50 {percentile(times, 0.5):.0f} ms, p95 {percentile(times, 0.95):.0f} ms, "
        f"max {max(times):.0f} ms"
    )


def peak_mib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def long_queries(texts: Sequence[str]) -> list[str]:
    """Different ones, each as long as a query may be."""
    whole = " ".join(" ".join(texts).split())
    need = SLOTS * MAX_QUERY_CHARS
    whole = whole * (need // max(len(whole), 1) + 1)
    return [whole[at : at + MAX_QUERY_CHARS] for at in range(0, need, MAX_QUERY_CHARS)]


@contextmanager
def indexing_beside(model: Embedder, texts: Sequence[str]) -> Iterator[list[int]]:
    """Batches of chunks one after the other in a thread; yields their sizes so far."""
    stop, done = threading.Event(), list[int]()

    def index() -> None:
        at = 0
        while not stop.is_set():
            batch = [texts[(at + n) % len(texts)] for n in range(BATCH)]
            model.embed(batch, query=False)
            done.append(len(batch))
            at += BATCH

    thread = threading.Thread(target=index)
    thread.start()
    try:
        yield done
    finally:
        stop.set()
        thread.join()


def main() -> int:
    directory = Path(sys.argv[1])
    before = resident_mib()
    began = time.perf_counter()
    model = embedder.load(directory, role="all")
    if model is None:
        raise SystemExit(f"no usable model in {directory}: {embedder.problem(directory)}")
    loading, held = time.perf_counter() - began, resident_mib()
    pairs = dataset.pairs()
    asked = [pair.question for pair in pairs]
    model.embed(asked[:1], query=True)  # warm
    times, questions = timed(model, asked)
    after, peak_short = resident_mib(), peak_mib()
    print(f"loading {loading:.1f} s")
    print(f"query to vector ({len(times)} questions): {spread(times)}")

    wanted = {source for pair in pairs for source in pair.relevant}
    cut = [c for c in dataset.chunks(dataset.sources()) if c.source_id in wanted]
    long = long_queries([c.text for c in cut])
    both = []
    with ThreadPoolExecutor(SLOTS) as pool:
        for _ in range(ROUNDS):
            for one, _vectors in pool.map(lambda q: timed(model, [q]), long):
                both += one
    peak_long = peak_mib()
    print(f"{SLOTS} queries of {MAX_QUERY_CHARS} characters at once: {spread(both)}")
    print(
        f"resident memory: before {before:.0f} MiB, model loaded {held:.0f} MiB, after the "
        f"questions {after:.0f} MiB; peak {peak_short:.0f} MiB, with {SLOTS} long queries at "
        f"once {peak_long:.0f} MiB"
    )

    chunks: dict[str, list[list[float]]] = {}
    for chunk in cut:
        chunks.setdefault(chunk.source_id, []).extend(model.embed([chunk.text], query=False))
    alike, others = [], []
    for n, (pair, vector) in enumerate(zip(pairs, questions, strict=True)):
        alike.append(best_alike(vector, [c for s in pair.relevant for c in chunks[s]]))
        another = pairs[(n + len(pairs) // 2) % len(pairs)]
        if not set(another.relevant) & set(pair.relevant):
            others.append(best_alike(vector, [c for s in another.relevant for c in chunks[s]]))
    for name, values in (("answering chunks", alike), ("another question's", others)):
        parts = ", ".join(f"p{q:.0%} {percentile(values, q):.3f}" for q in (0.05, 0.5, 0.95))
        print(f"cosine, {name}: {parts}")
    for floor in FLOORS:
        lost, noise = shares(floor, alike, others)
        print(f"floor {floor:.2f}: answers lost {lost:.1%}, noise let through {noise:.1%}")

    with indexing_beside(model, [c.text for c in cut]) as batches:
        busy, _ = timed(model, asked)
    verdict = "within" if percentile(busy, 0.95) <= WAIT * 1000 else "beyond"
    print(
        f"query to vector while {len(batches)} batches of {BATCH} chunks are indexed beside: "
        f"{spread(busy)}; p95 {verdict} the {WAIT * 1000:.0f} ms a search waits"
    )
    for miss in (missed := misses(times, alike, others)):
        print("missed:", miss)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
