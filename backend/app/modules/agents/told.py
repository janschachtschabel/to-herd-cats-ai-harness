"""What a chat had read when it asked an AI member (`toolbox/asking_agents.py`), kept with
its question (`question_reads`): the question stands in the person's direct messages with
the agent as her message, but its words may repeat anything the chat had read. A run that
is given such a question (as what it is asked, in its history window, by
`read_conversation`, or through an earlier run `search_past_runs` finds) notes the
question's message in `Reads.told` (journaled `read.told`), and what stands behind it
counts for that run:

- **where it may go**: the spaces, for the AI policy as it is at every check
  (`read_policy.reads_allowed_at`; also journaled in `Reads.own_spaces`, so that the run's
  own answers carry them on, `carried.py`), and a page, file, ticket or Drive link locked
  for AI or gone since blocks it as if the run had read it itself; the outside mark too;
- **who may read it**: the leak rule and the draft mark (`toolbox/writing.py`), unless the
  person released the question: then its words are what she says herself, as with whatever
  else is written after a release (`personal_mark.py`). A release never lifts the policy,
  a lock or the outside mark.

It is not a reading of the agent's own: `actor.allowed_actor` does not ask whether the
agent may read those spaces, for the person told it. The chat may be deleted since, or
the asking run never have got an answer: the row goes with the question alone. A question
whose row is missing is judged closed."""

import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.actor import Reads
from app.modules.agents.ask_models import QuestionReads
from app.modules.agents.ask_repository import AskRepository
from app.modules.agents.past_runs_repository import RunReads, event_reads
from app.modules.agents.read_repository import ReadRepository
from app.modules.ai.models import DataLocation
from app.modules.ai.policy import ANY, connection_allowed, strictest


@dataclass(slots=True)
class Behind:
    """What stands behind the questions a run was given, as it is now."""

    policy: set[uuid.UUID] = field(default_factory=set)  # every space: the AI policy
    readers: set[uuid.UUID] = field(default_factory=set)  # the leak rule's spaces
    drafts: set[uuid.UUID] = field(default_factory=set)
    outside: bool = False
    blocked: bool = False  # something locked for AI, trashed or gone since


async def behind(session: AsyncSession, org_id: uuid.UUID, told: Iterable[uuid.UUID]) -> Behind:
    asked = set(told)
    found = Behind()
    if not asked:
        return found
    rows = await _reached(AskRepository(session, org_id), asked)
    found.blocked = None in rows.values()
    known = {one: row for one, row in rows.items() if row is not None}
    unreleased = _unreleased(known, asked)
    reads = ReadRepository(session, org_id)
    for one, (_, noted) in known.items():
        now = await reads.now(noted)
        found.blocked |= now.blocked
        found.outside |= noted.outside
        found.policy |= noted.spaces | noted.own_spaces | now.spaces
        if one in unreleased:
            found.readers |= noted.spaces | now.spaces
            found.drafts |= noted.drafts | await reads.draft_spaces(noted.pages)
    return found


async def note(
    session: AsyncSession, org_id: uuid.UUID, reads: Reads, told: set[uuid.UUID]
) -> None:
    """The run was given these questions."""
    found = await behind(session, org_id, told)
    reads.told |= told
    reads.own_spaces |= found.policy
    reads.outside |= found.outside


async def refused(
    session: AsyncSession, org_id: uuid.UUID, told: set[uuid.UUID], location: DataLocation
) -> set[uuid.UUID]:
    """The questions whose words may not go to a model at `location` now."""
    if not told or await _may_go(session, org_id, told, location):
        return set()  # ordinarily all may: judged together
    return {one for one in told if not await _may_go(session, org_id, {one}, location)}


async def _may_go(
    session: AsyncSession, org_id: uuid.UUID, told: set[uuid.UUID], location: DataLocation
) -> bool:
    found = await behind(session, org_id, told)
    policies = await ReadRepository(session, org_id).policies(found.policy)
    return not found.blocked and connection_allowed(location, strictest([ANY, *policies]))


Row = tuple[bool, RunReads]  # released, what the chat had read


async def _reached(repo: AskRepository, asked: set[uuid.UUID]) -> dict[uuid.UUID, Row | None]:
    """The questions and those behind them (a chat that was given an answer resting on
    another question); None for one without its row."""
    rows: dict[uuid.UUID, Row | None] = {}
    open_ = asked
    while open_:
        loaded = {row.message_id: _row(row) for row in await repo.question_reads(open_)}
        rows |= {one: loaded.get(one) for one in open_}
        open_ = set().union(*(noted.told for _, noted in loaded.values())) - rows.keys()
    return rows


def _row(row: QuestionReads) -> Row:
    return row.released, event_reads(row.reads)


def _unreleased(rows: Mapping[uuid.UUID, Row], asked: set[uuid.UUID]) -> set[uuid.UUID]:
    """Those reached without passing a question she released."""
    found: set[uuid.UUID] = set()
    todo = list(asked)
    while todo:
        one = todo.pop()
        if one in found or one not in rows or rows[one][0]:
            continue
        found.add(one)
        todo.extend(rows[one][1].told)
    return found
