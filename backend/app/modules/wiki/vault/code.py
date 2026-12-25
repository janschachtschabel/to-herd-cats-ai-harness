"""Where a Markdown text is code: fenced blocks and inline spans. Links, embeds and tags
in there are text, for Obsidian and for the app."""

import re
from bisect import bisect_right
from collections.abc import Callable, Iterator

_FENCE = re.compile(r"^(?:[ \t>]|[-*+][ \t]|\d{1,9}[.)][ \t])*(`{3,}|~{3,})([^\n]*)$")
_RUN = re.compile(r"(?<!\\)`+")


class Code:
    """The code of one text, asked by position. Linear in the text's length."""

    def __init__(self, text: str) -> None:
        self._starts: list[int] = []
        self._ends: list[int] = []
        for start, end in _spans(text):
            self._starts.append(start)
            self._ends.append(end)

    def holds(self, position: int) -> bool:
        at = bisect_right(self._starts, position) - 1
        return at >= 0 and position < self._ends[at]


def replace(text: str, pattern: re.Pattern[str], new: Callable[[re.Match[str]], str]) -> str:
    """`pattern.sub` outside code."""
    code = Code(text)
    return pattern.sub(lambda m: m.group(0) if code.holds(m.start()) else new(m), text)


def _spans(text: str) -> Iterator[tuple[int, int]]:
    fence, opened = "", 0
    block = 0  # where the running paragraphs began
    position = 0
    for line in text.splitlines(keepends=True):
        match = _FENCE.match(line.rstrip("\r\n"))
        if fence:
            if match and match[1].startswith(fence) and not match[2].strip():
                yield opened, position + len(line)
                fence, block = "", position + len(line)
        elif match and not (match[1][0] == "`" and "`" in match[2]):
            yield from _inline(text, block, position)
            fence, opened = match[1], position
        elif not line.strip():
            yield from _inline(text, block, position)
            block = position
        position += len(line)
    if fence:
        yield opened, position
    else:
        yield from _inline(text, block, position)


def _inline(text: str, start: int, end: int) -> Iterator[tuple[int, int]]:
    """Code spans: a run of backticks up to the next run as long, within a paragraph."""
    runs = [(m.start(), m.end()) for m in _RUN.finditer(text, start, end)]
    after: dict[int, list[int]] = {}
    for index in range(len(runs) - 1, -1, -1):  # popped from the end: the nearest first
        after.setdefault(runs[index][1] - runs[index][0], []).append(index)
    index = 0
    while index < len(runs):
        opened, closed = runs[index]
        same = after[closed - opened]
        while same and same[-1] <= index:
            same.pop()
        if same:
            index = same[-1]
            yield opened, runs[index][1]
        index += 1
