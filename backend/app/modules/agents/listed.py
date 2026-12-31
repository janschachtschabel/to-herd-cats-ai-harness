"""What a list showed an agent. The journal notes the spaces of `list_tree` and
`list_boards`, not each page or board they named, as a run may go on when one of them is
locked meanwhile. Whoever hands such a list on later (`search_past_runs`, an answer over
`/mcp`) reads the ids back from its text and judges them as they stand then."""

import re
import uuid

from app.modules.agents.past_runs_repository import RunReads

LISTS = ("list_tree", "list_boards")
# `search_past_runs` shows a list again, its first line moved in and maybe cut.
_LINE = re.compile(r"^(?:  …?)?- (space|page|board) id=([0-9a-f-]{36}) ", re.MULTILINE)


def listed(text: str) -> RunReads:
    """The spaces (`own_spaces`), pages and boards the text of a list names."""
    named = RunReads()
    into = {"space": named.own_spaces, "page": named.pages, "board": named.boards}
    for kind, listed_id in _LINE.findall(text):
        into[kind].add(uuid.UUID(listed_id))
    return named
