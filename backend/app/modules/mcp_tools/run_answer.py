"""Whether a run's answer may leave through a token (design 2026-12-25, decision 7).

`/mcp` hands out nothing it would not read itself. An agent's answer may hold anything
its run read with the person's full rights, so it goes out only when all of that is
within the token's reach **now**: every space readable by the token's actor (its spaces ∩
the person's rights ∩ the spaces' AI policy for the client's data location), no page that
is a draft, trashed or locked for AI, nothing of Drive, and no personal mark (her mailbox,
her calendar, her own connectors). The answers a run was given from the conversation's
history count with what their runs read. Anything else stays in the app.
"""

from dataclasses import fields

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.modules.agents.past_runs_repository import PastRunRepository, RunReads
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.run_models import Run
from app.modules.messaging.models import Message


async def reads_behind(session: AsyncSession, run: Run) -> RunReads | None:
    """What the run read, with what the runs behind the answers in its history read;
    None when the person began the conversation afresh since (that history is cut off,
    so it cannot be judged)."""
    repo = ReadRepository(session, run.org_id)
    if run.started_at is None:
        return None
    fresh = await repo.fresh_start(run.conversation_id)
    if fresh is not None and fresh > run.started_at:
        return None
    history = await repo.said(run.conversation_id, run.started_at)
    runs = {said.run_id for said in history if said.run_id is not None} | {run.id}
    found = await PastRunRepository(session, run.org_id).reads(runs)
    return _together(list(found.values()))


async def may_leave(session: AsyncSession, actor: Actor, answer: Message, reads: RunReads) -> bool:
    """`actor`: the token's."""
    if answer.personal or reads.personal or reads.drafts:
        return False
    if reads.drive_links or reads.drive_files:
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
