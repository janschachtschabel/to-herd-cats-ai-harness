"""Chunks of the semantic index (plan M5 rest decision 15, task 11), pure.

`split(text)`: at most `CHUNK_CHARS` (2,000) characters, cut at headings and
paragraphs, `OVERLAP` (200) characters of the chunk before carried over; a block
beyond the limit is cut at sentences, then words, then inside a word. The cut is the
one Task 10 measured with (`scripts/embedding_eval/dataset.split`,
`tests/test_search_chunks.py` compares them). `source_text(title, body)`: what a
source is cut from, its title as a heading first (the measurement's sources carried
their heading in their title; an indexed page or ticket keeps it in its first chunk).
"""

import re

CHUNK_CHARS = 2_000
OVERLAP = 200
PIECE_CHARS = CHUNK_CHARS - OVERLAP - 2  # a piece, the carried tail and "\n\n" fit
_PARAGRAPHS = re.compile(r"\n\s*\n")
_PARTS = re.compile(r"(?<=[.!?:;])\s+|\s+(?=\S)")


def source_text(title: str, body: str) -> str:
    head = f"# {title.strip()}" if title.strip() else ""
    return "\n\n".join(part for part in (head, body.strip()) if part)


def _blocks(text: str) -> list[str]:
    """Paragraphs; a heading always starts a block of its own."""
    blocks: list[str] = []
    for para in _PARAGRAPHS.split(text):
        current: list[str] = []
        for line in para.splitlines():
            if line.startswith("#") and current:
                blocks.append("\n".join(current))
                current = []
            current.append(line)
        if current:
            blocks.append("\n".join(current))
    return [b.strip() for b in blocks if b.strip()]


def _pieces(block: str) -> list[str]:
    if len(block) <= PIECE_CHARS:
        return [block]
    out: list[str] = []
    current = ""
    for part in _PARTS.split(block):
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
