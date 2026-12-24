"""A deterministic stand-in for the embedding model (no network, no runtime): a text's
words hashed into `model.DIMENSION` buckets, normalised. Texts sharing words lie
close; it carries the pinned model's name, so an index it builds counts as the
model's. `calls` notes each batch's size; `fail` makes the next call raise."""

import hashlib
import math
import re

from app.modules.search import model

_WORD = re.compile(r"\w+")


class FakeEmbedder:
    def __init__(self, name: str = model.NAME) -> None:
        self._name = name
        self.calls: list[tuple[int, bool]] = []
        self.fail = False

    @property
    def name(self) -> str:
        return self._name

    @property
    def dimension(self) -> int:
        return model.DIMENSION

    def embed(self, texts: list[str], *, query: bool) -> list[list[float]]:
        if self.fail:
            raise RuntimeError("embedding failed")
        self.calls.append((len(texts), query))
        return [vector(text) for text in texts]


def vector(text: str) -> list[float]:
    values = [0.0] * model.DIMENSION
    for word in _WORD.findall(text.lower()):
        digest = hashlib.sha256(word.encode()).digest()
        values[int.from_bytes(digest[:4], "big") % model.DIMENSION] += 1.0
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    if norm == 1.0 and not any(values):
        values[0] = 1.0
    return [v / norm for v in values]
