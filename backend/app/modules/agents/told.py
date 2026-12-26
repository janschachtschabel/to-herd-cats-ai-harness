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
from collections.abc import Iterable
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.actor import Reads
from app.modules.agents.ask_repository import AskRepository
from app.modules.agents.past_runs_repository import RunReads, event_reads
from app.modules.agents.read_repository import ReadRepository
from app.modules.agents.whereabouts import Ids, Whereabouts, find
from app.modules.ai.models import DataLocation
from app.modules.ai.policy import connection_allowed


@dataclass(slots=True)
class Behind:
    """What stands behind the questions a run was given, as it is now."""

    policy: set[uuid.UUID] = field(default_factory=set)  # every space: the AI policy
    readers: set[uuid.UUID] = field(default_factory=set)  # the leak rule's spaces
    drafts: set[uuid.UUID] = field(default_factory=set)
    outside: bool = False
    blocked: bool = False  # something locked for AI, trashed or gone since


@dataclass(frozen=True, slots=True)
class Question:
    """One question: what its chat had read, and where that is now."""

    released: bool
    noted: RunReads
    now: Whereabouts

    @property
    def policy(self) -> set[uuid.UUID]:
        return self.noted.spaces | self.noted.own_spaces | self.now.spaces


Questions = dict[uuid.UUID, Question | None]  # None: one without its row


async def behind(session: AsyncSession, org_id: uuid.UUID, told: Iterable[uuid.UUID]) -> Behind:
    asked = set(told)
    found = Behind()
    questions = await _reached(session, org_id, asked)
    unreleased = _unreleased(questions, asked)
    for one, question in questions.items():
        if question is None:
            found.blocked = True
            continue
        noted, now = question.noted, question.now
        found.blocked |= now.blocked
        found.outside |= noted.outside
        found.policy |= question.policy
        if one in unreleased:
            found.readers |= noted.spaces | now.spaces
            found.drafts |= noted.drafts | now.drafts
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
    """The questions whose words may not go to a model at `location` now: for their own
    sake, or for that of a question behind them (the strictest policy of several spaces
    allows a location only if each of them does)."""
    questions = await _reached(session, org_id, told)
    spaces = set[uuid.UUID]().union(*(q.policy for q in questions.values() if q is not None))
    policies = await ReadRepository(session, org_id).policies_by_space(spaces)
    closed = {one for one, p in policies.items() if not connection_allowed(location, p)}
    out = {
        one
        for one, q in questions.items()
        if q is None or q.now.blocked or not q.policy.isdisjoint(closed)
    }
    more = set(out)
    while more:  # those that rest on one left out
        more = {
            one
            for one, q in questions.items()
            if one not in out and q is not None and not q.noted.told.isdisjoint(more)
        }
        out |= more
    return out & told


async def _reached(session: AsyncSession, org_id: uuid.UUID, asked: set[uuid.UUID]) -> Questions:
    """The questions and those behind them (a chat that was given an answer resting on
    another question), all looked up together: the number of statements does not grow
    with the questions."""
    if not asked:
        return {}
    rows = {
        row.message_id: (row.released, event_reads(row.reads))
        for row in await AskRepository(session, org_id).question_reads(asked)
    }
    together = Ids()
    for _, noted in rows.values():
        together.add(noted)
    found = await find(session, org_id, together)
    questions: Questions = dict.fromkeys(asked.union(*(n.told for _, n in rows.values())))
    for one, (released, noted) in rows.items():
        questions[one] = Question(released, noted, found.of(noted))
    return questions


def _unreleased(questions: Questions, asked: set[uuid.UUID]) -> set[uuid.UUID]:
    """Those reached without passing a question she released."""
    found: set[uuid.UUID] = set()
    todo = list(asked)
    while todo:
        one = todo.pop()
        question = questions.get(one)
        if one in found or question is None or question.released:
            continue
        found.add(one)
        todo.extend(question.noted.told)
    return found
