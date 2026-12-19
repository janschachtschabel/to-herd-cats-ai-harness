"""What an agent's earlier answer carries (re-checks RC18-1 and RC2-18-3): the spaces
the run that wrote it read, as its journal notes them (`Message.run_id`, that run's
`spaces` ∪ `own_spaces`, its take-up's `mark` events included,
`PastRunRepository.reads`). Where such an answer reaches a later run (its history
window, `read_conversation`), it is judged by the run's own policy check against the
policies of those spaces now: an answer the policy refuses for the run's connection
is left out (it never reaches the model and never ends the run); the spaces of an
answer kept join the run's `Reads.own_spaces`, and an answer of a run under the outside
mark marks the run it reaches (`outside_mark.py`) (the strictest policy and data location
only, never sight or the leak rule). Only spaces are carried: a page's own state
(`no_ai`, the trash, a move since) is not (a known limit, `docs/AI-AGENTS.md`).

One statement loads what all the runs read, one the policies of all their spaces.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.past_runs_repository import PastRunRepository
from app.modules.agents.read_repository import ReadRepository
from app.modules.ai.models import DataLocation
from app.modules.ai.policy import ANY, connection_allowed, strictest


@dataclass(slots=True)
class Judged:
    """Per run judged: the spaces it carries, if its answers may stay (`kept`); the
    runs whose answers are left out (`refused`); the kept ones that held something from
    outside (`outside`: their answers carry the outside mark on, `outside_mark.py`)."""

    kept: dict[uuid.UUID, set[uuid.UUID]] = field(default_factory=dict)
    refused: set[uuid.UUID] = field(default_factory=set)
    outside: set[uuid.UUID] = field(default_factory=set)

    def spaces_of(self, runs: Iterable[uuid.UUID]) -> set[uuid.UUID]:
        """The spaces the kept ones among `runs` carry."""
        found: set[uuid.UUID] = set()
        for run in runs:
            found |= self.kept.get(run, set())
        return found


async def judge(
    session: AsyncSession, org_id: uuid.UUID, runs: Iterable[uuid.UUID], location: DataLocation
) -> Judged:
    """Whether each run's answers may reach a run whose connection is at `location`."""
    noted = await PastRunRepository(session, org_id).reads(runs)
    carried = {run: reads.spaces | reads.own_spaces for run, reads in noted.items()}
    every: set[uuid.UUID] = set().union(*carried.values()) if carried else set()
    policies = await ReadRepository(session, org_id).policies_by_space(every)
    judged = Judged()
    for run, spaces in carried.items():
        policy = strictest([ANY, *(policies[s] for s in spaces if s in policies)])
        if connection_allowed(location, policy):
            judged.kept[run] = spaces
            if noted[run].outside:
                judged.outside.add(run)
        else:
            judged.refused.add(run)
    return judged
