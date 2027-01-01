"""What every tool of a run is and gets (plan M6 decisions 1 to 3).

A tool is a `ToolSpec`: its name and description for the model, the model of its
arguments (checked before it runs), and `run`, which does the work through the
services with the run's actor.

`run` gets a `ToolContext`. Its `session` is the transaction of the tool's step: the
host checked in it, first thing, that the run is still this take-up's (the run's row
locked), and writes the tool call's `run_event` in it after `run` returns. So a tool
that writes (through the services, with `ctx.actor`) commits its effect and its
journal entry together or not at all: a run taken up again finds the entry and does
not run the tool again, or finds none and finds no effect either. A tool never
commits, and never opens a transaction of its own.

`run` answers with a `ToolResult` (for the model; the loop frames and cuts it, the
event keeps all of it), or with `Wait` when the run must wait for a person (a
release, a question). The host then sets the run `waiting` in the same transaction,
records no result for the call, and the call is run again once the run is resumed.
What a tool read it notes in `ctx.reads` (the checks before every model call cover
it, and the event records it for a replay).

A tool an agent may use only with a person's release (`confirm`, plan M6 decision 4)
names what a call would change (`subjects`: each object with its version and space;
None for a call that changes nothing, such as `update_page`'s preview) and what a
person must be able to do there to release it (`action`, or `action_of` where that
depends on the call: `assign_ticket` asks the ticket service's rule); see
`approvals/gate.py`.

The contexts live in `contexts.py`; their names are re-exported here, where every tool
imports them.
"""

import uuid
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.permissions import Action
from app.modules.agents.toolbox.contexts import (
    CallContext as CallContext,
)
from app.modules.agents.toolbox.contexts import (
    CallRef as CallRef,
)
from app.modules.agents.toolbox.contexts import (
    Owed as Owed,
)
from app.modules.agents.toolbox.contexts import (
    RunRef as RunRef,
)
from app.modules.agents.toolbox.contexts import (
    ToolContext as ToolContext,
)
from app.modules.agents.toolbox.contexts import (
    WriteContext as WriteContext,
)
from app.runtime.loop import ToolResult

NOT_FOUND = "Nothing found (or not readable)."


class Effect(StrEnum):
    """What a tool does: reads, proposes (a human decides), or writes."""

    READ = "read"
    PROPOSE = "propose"
    WRITE = "write"


class Grant(StrEnum):
    """How an agent may use a tool (spec 8.1), from loose to strict."""

    ALLOW = "allow"
    CONFIRM = "confirm"
    BLOCK = "block"

    @property
    def strictness(self) -> int:
        return list(Grant).index(self)


@dataclass(frozen=True, slots=True)
class Subject:
    """An object a call would change, as it is now: a release is bound to `version`
    (0 for what has none); `space_id` is where a person must be able to do it."""

    kind: str
    id: uuid.UUID
    version: int
    space_id: uuid.UUID | None


@dataclass(frozen=True, slots=True)
class Wait:
    """The run waits for a person until `until` (then `waiting_timeout`)."""

    until: datetime


Runner = Callable[[ToolContext, Any], Awaitable[ToolResult | Wait]]
Subjects = Callable[[ToolContext, Any], Awaitable[list[Subject] | None]]
# The action a call needs, from its canonical arguments, for this actor (`action_of`).
ActionOf = Callable[[AsyncSession, Actor, dict[str, Any]], Awaitable[Action]]
# What a tool wants made before its transaction opens (`ToolSpec.ahead`): it gets short
# transactions of its own, the organisation, whom it serves (a run's asking person, a
# token's person or agent; `near.PER_PERSON` counts them) and the arguments. It changes
# nothing anybody sees: a file it stores has no row yet and goes with the worker's cleanup
# unless the tool names it (`file_making.py`).
Units = Callable[[], AbstractAsyncContextManager[AsyncSession]]
Ahead = Callable[[Units, uuid.UUID, uuid.UUID, Any], Awaitable[object | None]]
UnderWay = Callable[[ToolContext], Awaitable[bool]]


@dataclass(frozen=True, slots=True)
class RemoteTool:
    """An external MCP server's tool behind a spec (plan M8 decision 8; ids and names
    only): the host calls it outside the step's transaction (`agents/external_step.py`)."""

    server_id: uuid.UUID
    tool_id: uuid.UUID
    server_name: str
    tool_name: str  # as the server names it
    writes: bool  # classified `write` by an admin: level 4, always a person's release


@dataclass(frozen=True, slots=True)
class Prepared:
    """What an outside tool's first transaction hands its call (plain values: ids, an
    access, never a row or the session). `through_space_account`: the call goes
    through a space's connection; under the personal mark one that sends words then
    waits for the person's release of its arguments (plan M11 decision 22)."""

    through_space_account: bool


@dataclass(frozen=True, slots=True)
class OutsideTool:
    """A tool that asks a provider (plan M11 decision 23; `agents/outside_step.py` runs
    it): `prepare(ctx, args)` in the step's first transaction (a `Prepared`, or a
    `ToolResult`/`Wait` instead of asking), `call(prepared)` with no transaction open
    (its outcome, never raising for the provider's sake), `record(ctx, prepared,
    outcome)` in a second transaction (the result; it notes what was read in
    `ctx.reads`). Reading calls only: a lost worker's step asks again. `sends_words`:
    the call carries words the model wrote (a search text), so what the run read must
    be allowed to `external` first. `family`: what the per-run cap `limit()` counts
    (`exhausted`: the result once it is reached, `{limit}` filled in).

    A tool that sends (`send_mail`, plan M11 task 19) has `begin(ctx, prepared)`: it
    waits for the person's release (but `unasked`: where what is `prepared` may be
    sent by an agent that works on its own, `outside_sending.on_its_own`), and then
    `begin` runs in the first transaction (in a savepoint; a `ToolResult` is its refusal)
    and returns what `call` and `record` take; the entry then written says the outcome
    is unknown (`unknown`), committed before the call, so a lost worker's take-up
    replays it and never sends again; only that entry counts for the cap. Its outcome
    is written by `settle` right after the call, before the run is judged again (a run
    cancelled, lost or past its deadline meanwhile still records what the provider
    answered), and `record` then only words it."""

    prepare: Callable[[ToolContext, Any], Awaitable[Prepared | ToolResult | Wait]]
    call: Callable[[Any], Awaitable[Any]]
    record: Callable[[ToolContext, Any, Any], Awaitable[ToolResult]]
    sends_words: bool
    family: str
    limit: Callable[[], int]
    begin: Callable[[ToolContext, Any], Awaitable[Any]] | None = None
    unasked: Callable[[Any], bool] | None = None  # may be sent without a release
    unknown: str = ""
    exhausted: str | None = None
    # A sending tool's outcome written right after the call, in a transaction of its
    # own, whatever became of the run meanwhile (review M11 R19M-1), and what is
    # counted once that committed (R19M-7).
    settle: Callable[[AsyncSession, RunRef, Any, Any], Awaitable[None]] | None = None
    settled: Callable[[Any], None] | None = None


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """`level`: the lowest autonomy level (1 to 4) whose default allows the tool.
    `floor`: the loosest grant it can ever have (an external write tool: `confirm`).
    `explicit`: offered only to an agent with an entry for it (external tools).
    `remote`: an external tool, `outside`: one that asks a provider (`run` is never
    called for either). `ahead`: what the call makes before its transaction opens,
    never anything that reads for the caller or that anybody sees (`search`: the query's
    vector; `create_document`: the file, which no row names yet); `run` finds it in
    `ctx.ahead`. `under_way`: whether the call did its work already and only comes back
    for what it waits for: no release is asked again (`ask_agent`)."""

    name: str
    description: str
    args: type[BaseModel]
    run: Runner
    level: int = 1
    effect: Effect = Effect.READ
    subjects: Subjects | None = None  # None: the call changes no object (release: args)
    action: Action | None = None  # what the releasing person must be able to do there
    action_of: ActionOf | None = None  # instead of `action`, where the call decides it
    floor: Grant = Grant.ALLOW
    explicit: bool = False
    remote: RemoteTool | None = None
    outside: OutsideTool | None = None
    ahead: Ahead | None = None
    under_way: UnderWay | None = None

    async def needs(
        self, session: AsyncSession, actor: Actor, args: dict[str, Any]
    ) -> Action | None:
        """What `actor` must be able to do in each object's space to release the call."""
        if self.action_of is not None:
            return await self.action_of(session, actor, args)
        return self.action
