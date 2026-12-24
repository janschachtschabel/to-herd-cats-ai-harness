"""The corpus and the question pairs of the embedding comparison (plan M5 rest, Task 10,
Step 1).

The corpus is read from git at one fixed revision (`DOCS_REV`), never from the working
tree, so every run measures the same texts: the German documents under `docs/` (no
release notes, which repeat the others) cut into pages at their `##` headings (a section
longer than `PAGE_SPLIT` also at `###`), plus the demo's wiki pages and tickets as the
demo writes them. Each page is a source as a wiki page is one in the app: hits count per
source, a chunk for its source with its best rank (decision 18).

Chunks follow decision 15: at most `CHUNK_CHARS` (2,000) characters, cut at headings and
paragraphs, `OVERLAP` (200) characters carried over.

The pairs (`data/pairs.jsonl`) are written by hand. Each names the sources that answer it
(`relevant`) and a sentence copied from the first of them (`evidence`); `check` refuses a
pair whose source is unknown or whose evidence is not in that source's text, so a pair
that drifted from its text is never measured.

    uv run python -m scripts.embedding_eval.dataset check
    uv run python -m scripts.embedding_eval.dataset sources [--grep WORD]
    uv run python -m scripts.embedding_eval.dataset show SOURCE_ID
"""

import argparse
import ast
import json
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

DOCS_REV = "b8e6f083a1940330fccfc2ba55691edb1371a1c0"
DOCS = (
    "ANMELDUNG", "AGENTEN", "BENUTZUNG", "BETRIEB", "DRIVE", "HOSTINGER", "INSTALLATION",
    "KALENDER", "KI", "KONFIGURATION", "MAIL", "MCP", "NACHRICHTEN", "SICHERHEIT",
    "SICHERUNG", "STECKBRIEF", "TICKETS", "WIKI",
)  # fmt: skip
PAGE_SPLIT = 12_000
CHUNK_CHARS = 2_000
OVERLAP = 200
KINDS = ("paraphrase", "synonym", "typo", "english", "term")
PAIRS = Path(__file__).parent / "data" / "pairs.jsonl"


@dataclass(frozen=True)
class Source:
    id: str
    kind: str  # page | ticket
    title: str
    text: str


@dataclass(frozen=True)
class Chunk:
    source_id: str
    ordinal: int
    title: str
    text: str


@dataclass(frozen=True)
class Pair:
    id: str
    kind: str
    question: str
    relevant: tuple[str, ...]
    evidence: str


def _git_show(path: str) -> str:
    root = Path(__file__).resolve().parents[3]
    out = subprocess.run(  # noqa: S603 - git with fixed arguments
        ["git", "-C", str(root), "show", f"{DOCS_REV}:{path}"],  # noqa: S607 - git from PATH, as a developer runs it
        check=True,
        capture_output=True,
        text=True,
    )
    return out.stdout


def slug(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return re.sub(r"\s+", "-", text.strip())


def _sections(text: str, marker: str) -> list[tuple[str, str]]:
    """(heading, body) at lines starting with `marker`; the text before the first
    heading under the empty heading."""
    parts: list[tuple[str, str]] = []
    heading, lines = "", list[str]()
    fence = False
    for line in text.splitlines():
        if line.startswith("```"):
            fence = not fence
        if not fence and line.startswith(marker):
            parts.append((heading, "\n".join(lines).strip()))
            heading, lines = line[len(marker) :].strip(), []
            continue
        lines.append(line)
    parts.append((heading, "\n".join(lines).strip()))
    return [(h, b) for h, b in parts if b]


def _doc_sources(name: str) -> list[Source]:
    text = _git_show(f"docs/{name}.md")
    doc_title = next(
        (line[2:].strip() for line in text.splitlines() if line.startswith("# ")), name
    )
    sources: list[Source] = []
    for heading, body in _sections(text, "## "):
        pieces = _sections(body, "### ") if len(body) > PAGE_SPLIT else [("", body)]
        for sub, piece in pieces:
            title = " – ".join(t for t in (doc_title, heading, sub) if t)
            anchor = "/".join(slug(t) for t in (heading or "start", sub) if t)
            sources.append(Source(f"{name}#{anchor}", "page", title, piece))
    return sources


def _constants(code: str) -> dict[str, str]:
    """The module's top-level `NAME = "text"` assignments, read without importing it."""
    found: dict[str, str] = {}
    for node in ast.parse(code).body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            found[node.targets[0].id] = node.value.value
    return found


def _demo_sources() -> list[Source]:
    pages = _constants(_git_show("backend/app/demo/pages.py"))
    found = [
        Source("demo#handbuch", "page", "Handbuch", pages["HANDBOOK"]),
        Source("demo#urlaub", "page", "Urlaub", pages["LEAVE"]),
    ]
    code = _git_show("backend/app/demo/tickets.py")
    names = _constants(code)
    for match in re.finditer(r'description_md="([^"]+)"', code):
        head = code[: match.start()].rsplit("title=", 1)[1].split(",", 1)[0].strip()
        title = names.get(head) or head.strip('"')
        found.append(Source(f"ticket#{slug(title)}", "ticket", title, match.group(1)))
    return found


def sources() -> list[Source]:
    found = [s for name in DOCS for s in _doc_sources(name)] + _demo_sources()
    twice = [i for i, n in Counter(s.id for s in found).items() if n > 1]
    if twice:
        raise SystemExit(f"source ids twice: {twice}")
    return found


def _blocks(text: str) -> list[str]:
    """Paragraphs; a heading always starts a block of its own."""
    blocks: list[str] = []
    for para in re.split(r"\n\s*\n", text):
        current: list[str] = []
        for line in para.splitlines():
            if line.startswith("#") and current:
                blocks.append("\n".join(current))
                current = []
            current.append(line)
        if current:
            blocks.append("\n".join(current))
    return [b.strip() for b in blocks if b.strip()]


PIECE_CHARS = CHUNK_CHARS - OVERLAP - 2  # a piece, the carried tail and "\n\n" fit


def _pieces(block: str) -> list[str]:
    """A block beyond the limit, cut at sentences, then at words, then inside a word."""
    if len(block) <= PIECE_CHARS:
        return [block]
    out: list[str] = []
    current = ""
    for part in re.split(r"(?<=[.!?:;])\s+|\s+(?=\S)", block):
        for word in (part[i : i + PIECE_CHARS] for i in range(0, len(part), PIECE_CHARS)):
            if current and len(current) + 1 + len(word) > PIECE_CHARS:
                out.append(current)
                current = ""
            current = f"{current} {word}" if current else word
    if current:
        out.append(current)
    return out


def _tail(text: str) -> str:
    tail = text[-OVERLAP:]
    cut = tail.find(" ")
    return tail[cut + 1 :] if 0 <= cut < len(tail) - 1 else tail


def split(text: str) -> list[str]:
    """Decision 15: ≤ 2,000 characters, cut at headings and paragraphs, 200 carried."""
    chunks: list[str] = []
    current = ""
    for piece in (p for b in _blocks(text) for p in _pieces(b)):
        joined = f"{current}\n\n{piece}" if current else piece
        if current and len(joined) > CHUNK_CHARS:
            chunks.append(current)
            joined = f"{_tail(current)}\n\n{piece}"
        current = joined
    if current:
        chunks.append(current)
    return chunks


def chunks(found: list[Source]) -> list[Chunk]:
    return [Chunk(s.id, i, s.title, t) for s in found for i, t in enumerate(split(s.text))]


def pairs(path: Path = PAIRS) -> list[Pair]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            out.append(
                Pair(row["id"], row["kind"], row["question"], tuple(row["relevant"]),
                     row["evidence"])
            )  # fmt: skip
    return out


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def check(found: list[Source], given: list[Pair]) -> list[str]:
    by_id = {s.id: s for s in found}
    problems = []
    for id_, n in Counter(p.id for p in given).items():
        if n > 1:
            problems.append(f"{id_}: id twice")
    for p in given:
        if p.kind not in KINDS:
            problems.append(f"{p.id}: kind {p.kind!r}")
        missing = [r for r in p.relevant if r not in by_id]
        if missing or not p.relevant:
            problems.append(f"{p.id}: unknown source {missing}")
            continue
        if _squash(p.evidence) not in _squash(by_id[p.relevant[0]].text):
            problems.append(f"{p.id}: evidence not in {p.relevant[0]}")
    return problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="embedding_eval.dataset")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    listing = sub.add_parser("sources")
    listing.add_argument("--grep")
    show = sub.add_parser("show")
    show.add_argument("source_id")
    args = parser.parse_args(argv)
    found = sources()
    if args.command == "sources":
        for s in found:
            if not args.grep or args.grep.lower() in s.text.lower():
                print(f"{s.id}\t{len(s.text)}\t{s.title}")
        return 0
    if args.command == "show":
        print(next(s.text for s in found if s.id == args.source_id))
        return 0
    given = pairs()
    problems = check(found, given)
    for line in problems:
        print(line)
    kinds = Counter(p.kind for p in given)
    pieces = chunks(found)
    print(
        f"{len(found)} sources, {len(pieces)} chunks, {len(given)} pairs "
        f"({', '.join(f'{k} {kinds[k]}' for k in KINDS)}), {len(problems)} problems"
    )
    return 1 if problems or len(given) < 150 else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
