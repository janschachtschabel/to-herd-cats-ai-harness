"""Every tool a run can have (plan M6 decision 3), with the lowest autonomy level
whose default allows it (1 reads, 2 proposes, 3 writes inside; spec 8.2) and its
effect. A tool that is not listed here can never run: a run offers only listed tools
its grants allow (`policy.py`), and a call to any other name is a bad call.

To add a tool: write its arguments' model and its `run` (see `base.py`; reading tools
in `reading.py`, `listing.py`, `conversation.py`, `past_runs.py`,
`skill_tools.py`, `calendar_reading.py`, `calendar_free_time.py`), and list it with
its description, level and effect in `catalog_reading.py` (reading tools),
`catalog_acting.py` (asking, proposing, writing), `catalog_boards.py` (whiteboards),
`catalog_files.py` (Word and Excel files) or `catalog_automating.py` (automatic tasks).
A writing tool writes through the services with `ctx.actor` in `ctx.session` (its effect
and its journal entry commit together); it checks its rights itself, before it writes.
"""

from app.modules.agents.toolbox.base import ToolSpec
from app.modules.agents.toolbox.catalog_acting import ACTING
from app.modules.agents.toolbox.catalog_automating import AUTOMATING
from app.modules.agents.toolbox.catalog_boards import BOARDS
from app.modules.agents.toolbox.catalog_files import FILES
from app.modules.agents.toolbox.catalog_reading import READING
from app.modules.agents.toolbox.policy import ASSISTANT_ONLY, NOT_ASSISTANT

CATALOG: dict[str, ToolSpec] = {
    spec.name: spec for spec in (*READING, *ACTING, *BOARDS, *FILES, *AUTOMATING)
}


def offered(*, assistant: bool) -> list[ToolSpec]:
    """The tools an agent can have at all (`assistant`: the AI chat's), in the catalog's
    order; which of them a run offers its model: `policy.allowed`."""
    hidden = NOT_ASSISTANT if assistant else ASSISTANT_ONLY
    return [spec for spec in CATALOG.values() if spec.name not in hidden]
