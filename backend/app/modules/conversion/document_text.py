"""What the readers of PDF and Office files share (spec 2026-12-30, light reading), pure:
the text gathered as Markdown (`Blocks`), and when to stop reading."""

import re
import resource
import time

from app.core.markdown_escape import clean
from app.modules.conversion.texts import MAX_CHARS, Markdown, cut, plain_line

_COUNTED = re.compile(r"[0-9]{1,9}\.")  # what Markdown itself takes for a number
CPU_SHARE = 0.7  # of the child's CPU time: what is read by then is kept, as truncated


class Protected(ValueError):
    """The file asks for a password (`conversion.protected`)."""


def out_of_time() -> bool:
    """Whether the process used most of its CPU limit (never without one)."""
    limit, _ = resource.getrlimit(resource.RLIMIT_CPU)
    return limit != resource.RLIM_INFINITY and time.process_time() > CPU_SHARE * limit


def escaped(text: str, line_end: str = "\\\n") -> str:
    """A paragraph's text with nothing in it marking anything up; its line breaks become
    `line_end` (a hard break unless named otherwise)."""
    lines = (plain_line(" ".join(line.split())) for line in clean(text).split("\n"))
    return line_end.join(line for line in lines if line)


class Blocks:
    """Blocks of Markdown one after another, until more than a page's length is there."""

    def __init__(self) -> None:
        self._parts: list[str] = []
        self._size = 0
        self._depth = -1  # of the list item before, -1 after anything else
        self.truncated = False

    @property
    def full(self) -> bool:
        return self._size > MAX_CHARS

    def add(self, block: str, *, item: bool = False) -> None:
        """`block` is Markdown already; an `item` follows another without a blank line."""
        if not block.strip():
            return
        if self.full:
            self.truncated = True
            return
        if self._parts:
            block = ("\n" if item and self._depth >= 0 else "\n\n") + block
        self._parts.append(block)
        self._size += len(block)
        if not item:
            self._depth = -1

    def paragraph(self, text: str) -> None:
        self.add(escaped(text))

    def heading(self, text: str, level: int) -> None:
        if title := escaped(text, " "):
            self.add("#" * min(max(level, 1), 6) + " " + title)

    def item(self, text: str, depth: int, label: str = "") -> None:
        """A list item, at most one level below the one before (deeper is code to
        Markdown); `label` is its number, as the file shows it."""
        counted = _COUNTED.fullmatch(label)
        if words := escaped(text if counted else f"{label} {text}", " "):
            depth = min(max(depth, 0), self._depth + 1, 8)
            self.add("    " * depth + f"{label if counted else '-'} {words}", item=True)
            self._depth = depth

    def markdown(self) -> Markdown:
        found = cut("".join(self._parts))
        return Markdown(found.text, found.truncated or self.truncated)
