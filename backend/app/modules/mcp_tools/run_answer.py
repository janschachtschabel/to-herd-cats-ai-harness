"""Whether a run's answer may leave through a token (design 2026-12-25, decision 7).

`/mcp` hands out nothing it would not read itself. An agent's answer may hold anything
its run read with the person's full rights, so it goes out only when all of that is
within the token's reach **now**: every space readable by the token's actor (its spaces ∩
the person's rights ∩ the spaces' AI policy for the client's data location), no page that
is a draft, trashed or locked for AI, nothing of Drive, and no personal mark (her mailbox,
her calendar, her own connectors).

What stands behind an answer is what its run read and what every run read whose answers
it was given, and those before them: an agent repeats what it reads. The runs come from
the journal (`agents/take_up.py`), so deleting an old answer takes nothing away. It is
judged closed: a run that called a tool not in `JUDGED` (whose journal does not say all
it brought: calendars, external servers, Drive, mail, past runs) keeps its answer, and
every answer that rests on it, in the app. A new tool stays out until it is decided here
(`tests/test_run_answer_tools.py`). So does an answer that rests on a question the
person's AI chat asked in her name (`agents/told.py`): the chat reads with all her rights
and with tools no token has.
"""

import re
import uuid
from dataclasses import fields

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.agents.past_runs_repository import PastRunRepository, RunReads
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.run_models import Run
from app.modules.mcp_tools.repository import TokenRunRepository
from app.modules.messaging.models import Message

MAX_RUNS = 200  # behind one answer; more are not judged, so it stays in the app
CONVERSATION = "read_conversation"
TREE = "list_tree"
# The tools whose journal says everything they brought, or that bring nothing.
JUDGED = frozenset(
    {
        *("search", "read_page", "read_attachment", "read_ticket", TREE, "list_versions"),
        *("search_tickets", CONVERSATION, "load_skill", "ask_user", "submit_result"),
        *("propose_page_change", "propose_new_page", "propose_skill", "propose_event"),
        *("update_memory", "comment_ticket", "set_ticket_status", "create_ticket"),
        *("link_ticket_page", "update_page", "create_page", "assign_ticket", "post_message"),
        *("create_event", "update_event"),
        *("list_boards", "read_board", "suggest_board_notes"),
    }
)
# The others of the catalog, named so that each is a decision (external ones too).
KEPT_IN = frozenset(
    {
        # no event's id is noted, so it cannot be judged again once it turned private
        *("list_calendars", "list_events", "read_event", "find_free_time"),
        *("search_past_runs", "invite_external", "read_channel"),
        *("list_drive_links", "search_drive", "read_drive_file"),
        *("search_mail", "read_mail", "draft_mail", "send_mail"),
        *("list_automations", "create_automation"),  # only alone in her DM
        *("list_agents", "ask_agent"),  # the AI chat's alone, which no token reaches
    }
)
# What `list_tree` and `list_boards` named: the journal notes no page of a list,
# as a run may go on when one is locked meanwhile; its answer is judged by them all.
_LISTED = re.compile(r"^- (space|page|board) id=([0-9a-f-]{36}) ", re.MULTILINE)


async def reads_behind(session: AsyncSession, run: Run) -> RunReads | None:
    """What the run read, with what the runs behind it read; None when that cannot be
    judged."""
    if run.started_at is None:
        return None
    repo = TokenRunRepository(session, run.org_id)
    behind: set[uuid.UUID] = set()
    listed = RunReads()
    into = {"space": listed.own_spaces, "page": listed.pages, "board": listed.boards}
    found = {run.id}
    while found:
        behind |= found
        if len(behind) > MAX_RUNS or await repo.known(found) != found:
            return None
        noted = await repo.behind(found)
        whole = found - noted.keys()  # nothing noted: by the conversation as it stands
        for run_id, tool, text in await repo.calls(found):
            if tool not in JUDGED:
                return None
            if tool == CONVERSATION:
                whole.add(run_id)
            for kind, listed_id in _LISTED.findall(text):
                into[kind].add(uuid.UUID(listed_id))
        found = set().union(*noted.values()) | await repo.earlier(whole, MAX_RUNS + 1)
        found -= behind
    reads = await PastRunRepository(session, run.org_id).reads(behind)
    return _together([*reads.values(), listed])


async def may_leave(session: AsyncSession, actor: Actor, answer: Message, reads: RunReads) -> bool:
    """`actor`: the token's."""
    if answer.personal or reads.personal or reads.drafts:
        return False
    if reads.drive_links or reads.drive_files or reads.told:
        return False
    repo = ReadRepository(session, actor.org_id)
    now = await repo.now(reads)
    if now.blocked or await repo.draft_spaces(reads.pages):
        return False
    spaces = reads.spaces | reads.own_spaces | now.spaces
    return await repo.still_visible(actor, spaces) == spaces


def _together(reads: list[RunReads]) -> RunReads:
    whole = RunReads()
    for one in reads:
        for name in (field.name for field in fields(RunReads)):
            setattr(whole, name, getattr(whole, name) | getattr(one, name))
    return whole
