"""What a run's take-up gives it, journaled once (re-checks RC18-1, RC2-18-1, RC2-18-3).

Before its first model call a run is given the place's space (a channel's, a
thread's), a page thread's page, the memory pages of its briefing (their spaces and
pages, the draft spaces among them) and its history window. The window is judged
first (`judged_history`): an agent's answer whose carried spaces the run's policy
refuses for its connection is left out (`carried.judge`), the kept answers' spaces in
the window join `Reads.own_spaces`, and a marked message among them marks the run
(`personal_mark.py`). A question the person's chat asked in her name is judged by what
that chat had read (`told.py`), left out alike. A message from outside in the window, an
answer of a run under the outside mark, and the thread of a ticket from outside give it
the outside mark (`outside_mark.py`, `read.outside`).

Everything of that the journal does not hold yet goes on one `mark` event (`fact`):
`spaces`, `read.pages`, `read.drafts`, `read.own_spaces`, `read.personal`,
`read.outside`, `read.told` (the chats' questions), `left_out` (how many answers and
questions the window would have held were left out: a count, never an id) and `runs`
(the runs that wrote the answers it was given:
what stands behind its own answer, also once those are deleted,
`mcp_tools/run_answer.py`). So a run's journal equals its `Reads`: `journal.replay`
restores it, and `PastRunRepository.reads` reads it, which is what the run's own answers
carry into later runs. A take-up again that
adds nothing new writes nothing.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents import carried, personal_mark, told
from app.modules.agents.actor import Reads
from app.modules.agents.journal import Replay
from app.modules.agents.step_records import Snapshot
from app.modules.ai.models import DataLocation
from app.runtime.context import Turn, window


@dataclass(frozen=True, slots=True)
class History:
    """The history the run is given: its turns without the messages left out, how many
    were left out, and the spaces the kept ones in its window carry."""

    turns: list[Turn]
    left_out: int = 0
    carried: frozenset[uuid.UUID] = frozenset()
    outside: bool = False  # the window holds something from outside (outside_mark.py)
    behind: frozenset[uuid.UUID] = frozenset()  # the runs that wrote those answers
    told: frozenset[uuid.UUID] = frozenset()  # the chats' questions in it (told.py)


async def judged_history(
    session: AsyncSession,
    org_id: uuid.UUID,
    turns: Sequence[Turn],
    location: DataLocation,
    own_run: uuid.UUID,
) -> History:
    """The turns with every answer left out whose run read what may not go to
    `location` (the run's own messages are its own reads: never judged), and every
    question of a chat that had read such (`told.py`); the question that asked this very
    run stays: the check before the first model call ends the run."""
    runs = {turn.run for turn in turns if turn.run is not None and turn.run != own_run}
    earlier = {turn.told for turn in turns if turn.told is not None and not turn.keep}
    judged = await carried.judge(session, org_id, runs, location)
    out = judged.refused | await told.refused(session, org_id, earlier, location)
    kept = [turn for turn in turns if turn.keep or not {turn.run, turn.told} & out]
    left_out = sum(turn not in kept for turn in window(turns))  # the window's
    in_window = personal_mark.runs_in_window(kept) - {own_run}
    questions = {turn.told for turn in window(kept) if turn.told is not None}
    behind = await told.behind(session, org_id, questions)
    outside = any(turn.outside for turn in window(kept)) or bool(in_window & judged.outside)
    return History(
        kept,
        left_out,
        frozenset(judged.spaces_of(in_window) | behind.policy),
        outside or behind.outside,
        frozenset(in_window),
        frozenset(questions),
    )


def fact(
    reads: Reads, before: Snapshot, *, given: History, noted: Replay
) -> dict[str, object] | None:
    """The `mark` event of what the take-up added to `reads` since `before` (the
    journal's), with the count of answers left out and the runs behind the others unless
    the journal (`noted`) holds them; None when there is nothing new."""
    (spaces, pages, _, drafts, own_spaces, _, _, before_told, _), personal, outside, _ = before
    read: dict[str, object] = {"personal": True} if reads.personal and not personal else {}
    if reads.outside and not outside:
        read["outside"] = True
    for key, now, then in (
        ("pages", reads.pages, pages),
        ("drafts", reads.drafts, drafts),
        ("own_spaces", reads.own_spaces, own_spaces),
        ("told", reads.told, before_told),
    ):
        if now - then:
            read[key] = sorted(str(value) for value in now - then)
    made: dict[str, object] = {"read": read, "source": personal_mark.CONVERSATION}
    if reads.spaces - spaces:
        made["spaces"] = sorted(str(space) for space in reads.spaces - spaces)
    if given.left_out and given.left_out != noted.left_out:
        made["left_out"] = given.left_out
    known = noted.behind or frozenset()
    if given.behind - known:
        made["runs"] = sorted(str(run) for run in given.behind - known)
    if not read and len(made) == 2:
        return None
    if noted.behind is None:  # said once, also that there are none
        made.setdefault("runs", [])
    return made
