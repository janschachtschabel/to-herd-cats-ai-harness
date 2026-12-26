"""The contexts a tool gets (plan M6 decisions 1 to 3; `base.py` says what a tool does
with them): `CallContext` for any caller, `WriteContext` for a writer, `ToolContext` for
a run's call, with the run (`RunRef`) and the model's call (`CallRef`) it works for."""

import uuid
from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.authorship import Authorship
from app.core.principal import Principal
from app.modules.agents.actor import Reads
from app.modules.agents.repository import AgentRepository
from app.modules.agents.scope import PlaceKind, place_of
from app.modules.ai.models import DataLocation
from app.modules.wiki.models import VersionSource


@dataclass(frozen=True, slots=True)
class RunRef:
    """The run a tool works for (ids only)."""

    id: uuid.UUID
    org_id: uuid.UUID
    agent_id: uuid.UUID
    user_id: uuid.UUID
    conversation_id: uuid.UUID
    reply_to: uuid.UUID | None = None  # the thread its messages go to (None: top level)
    chain_depth: int = 0  # handovers from agent to agent that led to the run
    # A run of the person's own automation (one-off, recurring, heartbeat; never an
    # event rule's): it may use what is hers (`agents/own_things.py`, plan M11 J7).
    own_automation: bool = False
    # An event rule's run: its trigger is someone else's doing, so it never uses what
    # is the person's own, wherever it sits (`own_things.person_of`, review R18-4).
    event_rule: bool = False
    # The tools the run offers its model, by name (None: a tool called directly).
    offered: frozenset[str] | None = None


@dataclass(frozen=True, slots=True)
class CallRef:
    """The model's tool call a tool runs for: its step and the provider's call id
    (unique together within a run; stable when the run is taken up again)."""

    step: int
    id: str


@dataclass(frozen=True, slots=True)
class CallContext:
    """What a tool needs that does not belong to a run: the transaction, the actor
    whose rights it uses, the data location the AI policy treats the reader as, and
    what was read. A reading tool that takes only this can also serve a caller from
    outside a run (`/mcp`, plan M8 task 2); mypy keeps it from reaching for a run."""

    session: AsyncSession
    actor: Actor
    location: DataLocation
    reads: Reads
    # What `ToolSpec.ahead` made before the transaction opened (None: nothing).
    ahead: object | None = field(default=None, kw_only=True, repr=False)

    @property
    def agent_self(self) -> uuid.UUID | None:
        """The agent a caller acts as, where "me" means an agent rather than the
        actor (an agent token at `/mcp`); a run's "me" is its asker."""
        return None

    def offers(self, tool: str) -> bool:
        """Whether the caller has the tool too: `search` finds nothing of a kind whose
        reading tool is switched off for the agent."""
        return True

    async def alone_with(self) -> uuid.UUID | None:
        """The person the caller answers alone, if it does: a run in her DM alone with
        its agent (the place `ALONE`). Only there does a tool hand over what is hers
        alone (her calendars: `calendars/agent_sight.py`); None outside a run."""
        return None

    @property
    def from_outside(self) -> bool:
        """Whether the caller is a client outside the system (a token at `/mcp`), which
        the calendar's reading tools serve by plan M10 decision 21: within the token's
        spaces by the lists' rule alone, private events busy, no event one only attends
        and no mirrored calendar (`calendars/agent_sight.for_client`)."""
        return False


@dataclass(frozen=True, slots=True)
class WriteContext(CallContext):
    """What a writing tool needs besides: for whom it writes, how it keys what it
    writes, and where it may post. A run (`ToolContext`) writes for its agent, keyed by
    the run (a run taken up again writes nothing twice); a person's token at `/mcp`
    (`mcp_tools/context.py`) writes for the person with the token's name."""

    @property
    def by(self) -> Authorship:
        raise NotImplementedError

    @property
    def source(self) -> VersionSource:
        """The source of a page version the tool writes."""
        raise NotImplementedError

    def key(self, name: str, *parts: object) -> uuid.UUID:
        """A key for what a call writes (a message's `client_id`)."""
        raise NotImplementedError

    def binding(self) -> uuid.UUID:
        """What a preview's token is bound to (`update_page`): stable across the calls
        of one writer."""
        raise NotImplementedError

    def answers_in(self, conversation_id: uuid.UUID) -> bool:
        """Whether the conversation is the one the writer answers in."""
        raise NotImplementedError

    async def posts_in(self, space_id: uuid.UUID) -> bool:
        """Whether the writer may post in a channel of the space at all (the rights and
        the write scope are checked by the service besides)."""
        raise NotImplementedError


@dataclass(slots=True)
class Owed:
    """What one call owes before it writes: under the personal mark, the person's
    release, noted by the checks (`writing.leaks_into`) and asked by `writing.effect`
    once nothing else refused the call (module review M8 3, H3)."""

    release: bool = False


@dataclass(frozen=True, slots=True)
class ToolContext(WriteContext):
    run: RunRef
    call: CallRef | None = None  # None only outside a run (a tool called directly)
    # The asking person released this call (`approvals/gate.py`): under the personal
    # mark it may write outside its own DM alone with her (`writing.release_first`).
    released: bool = False
    # Under the personal mark, a call the gate found to change nothing (`update_page`'s
    # preview): it runs without a release, yet never writes (`writing.effect`), and
    # its result is the asker's alone like every event of a marked run (`runs.py`).
    previewing: bool = False
    owed: Owed = field(default_factory=Owed)  # this call's, fresh for each call

    @property
    def by(self) -> Authorship:
        """What the tool writes is written for the agent, naming the run."""
        return Authorship(Principal.agent(self.run.agent_id), self.run.id)

    @property
    def source(self) -> VersionSource:
        return VersionSource.AGENT

    def key(self, name: str, *parts: object) -> uuid.UUID:
        """Stable within the run, from the call's arguments."""
        return uuid.uuid5(self.run.id, ":".join([name, *map(str, parts)]))

    def binding(self) -> uuid.UUID:
        return self.run.id

    def offers(self, tool: str) -> bool:
        return self.run.offered is None or tool in self.run.offered

    def answers_in(self, conversation_id: uuid.UUID) -> bool:
        return conversation_id == self.run.conversation_id

    async def alone_with(self) -> uuid.UUID | None:
        run = self.run
        place = await place_of(self.session, run.org_id, run.conversation_id, run.user_id)
        return run.user_id if place is not None and place.kind == PlaceKind.ALONE else None

    async def posts_in(self, space_id: uuid.UUID) -> bool:
        """In a channel of a space the agent is a member of."""
        repo = AgentRepository(self.session, self.run.org_id)
        return space_id in await repo.member_space_ids(self.run.agent_id)
