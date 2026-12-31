"""The start of a message's Markdown for a list of notifications. A mention, a link or a
wiki link is never cut in two: its half would show the reader ids and brackets."""

import re

SNIPPET_CHARS = 140
# What is loaded to find the end of a token that begins before the cut. A longer one (a
# very long address) is cut; the client then shows its text alone (`search/snippet.ts`).
LOADED_CHARS = SNIPPET_CHARS + 400

_TOKEN = re.compile(r"\[\[[^\]\n]*\]\]|[@!]?\[[^\]\n]*\]\([^)\n]*\)")


def start_of(markdown: str) -> str:
    """The first `SNIPPET_CHARS` characters, and the rest of a token that crosses the cut."""
    for token in _TOKEN.finditer(markdown):
        if token.start() >= SNIPPET_CHARS:
            break
        if token.end() > SNIPPET_CHARS:
            return markdown[: token.end()]
    return markdown[:SNIPPET_CHARS]
