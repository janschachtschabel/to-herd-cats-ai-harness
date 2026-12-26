"""Messages as their reader is shown them: with whom they mention, their reactions
summed up (`mine` from the reader's side), the author's name (a person's, or an
agent's through `agent_hooks`), and a system message's
timeline entry read from its body (a key with parameters, for the client to word),
the ids in it named (people, ticket statuses, parent tickets, sprints, linked pages). For
messages the reader has been allowed to see; at most seven queries for a whole page. A
linked page, a status, a sprint or a ticket the reader cannot see (or that is gone) is left out:
neither its name nor its id (review M4 P1; the raw body is never shown either, see
`MessageOut`)."""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, can, space_ids_with
from app.core.actor import Actor
from app.core.principal import SYSTEM_ID, PrincipalType
from app.modules.ai.models import BudgetScope
from app.modules.messaging.agent_hooks import agent_hooks
from app.modules.messaging.models import Message, MessageKind
from app.modules.messaging.social_repository import (
    MentionRepository,
    ReactionRepository,
    ReactionSummary,
)
from app.modules.messaging.ticket_hooks import ticket_hooks
from app.modules.users.repository import UserRepository
from app.modules.wiki.visibility import PageReader
from app.runtime.faults import Fault

# Timeline keys whose `from`/`to` are ids, by what they name.
PERSON_KEYS = frozenset({"ticket.assigned", "ticket.unassigned"})
STATUS_KEYS = frozenset({"ticket.status_changed"})
TICKET_KEYS = frozenset({"ticket.parent_changed"})
SPRINT_KEYS = frozenset({"ticket.sprint_changed"})
PAGE_KEYS = frozenset({"ticket.page_linked", "ticket.page_unlinked"})


@dataclass(frozen=True, slots=True)
class SystemValue:
    """A value a timeline entry changed from or to, and its name where it is an id of
    something named (null if that is gone, or for plain values: dates, priorities)."""

    value: str
    name: str | None


# Why a run stopped, beyond its reason, as a notice says it: the asking person's own
# connector held the answer back (`agents/closing.PERSONAL_DETAIL`), or what went wrong
# with the model call (`runtime/faults.Fault`, a fixed word, never the provider's).
PERSONAL_CONNECTOR: Literal["personal_connector"] = "personal_connector"
StopDetail = Literal["personal_connector"] | Fault


@dataclass(frozen=True, slots=True)
class SystemEntry:
    """A timeline entry: the page or ticket event (`key`), who caused it, the restored
    version's `number` (only for `page.version_restored`), and for a ticket change the
    `old` and `new` value (null where there was none, and for title and
    description, which the timeline never carries)."""

    key: str
    actor_id: uuid.UUID | None
    actor_name: str | None
    number: int | None
    old: SystemValue | None = None
    new: SystemValue | None = None
    actor_type: PrincipalType = PrincipalType.USER  # an agent's change: `agent`
    run_id: uuid.UUID | None = None  # the agent's run that made the change
    automation_id: uuid.UUID | None = None  # `automation.started`: whose term (plan M7)
    budget_scope: BudgetScope | None = None  # `run.stopped` by a budget: whose limit
    stop_detail: StopDetail | None = None  # `run.stopped`


@dataclass(frozen=True, slots=True)
class _Names:
    people: dict[uuid.UUID, str]  # people and agents (whose ids name no person)
    statuses: dict[uuid.UUID, str]
    tickets: dict[uuid.UUID, str]  # keys (`HC-12`)
    sprints: dict[uuid.UUID, str]
    pages: dict[uuid.UUID, str]  # these four: only those the reader sees

    def of(self, key: str, value: object) -> SystemValue | None:
        if not isinstance(value, str):
            return None
        ref = _uuid(value)
        if key in PERSON_KEYS:
            return SystemValue(value=value, name=self.people.get(ref) if ref else None)
        if key in PAGE_KEYS | STATUS_KEYS | TICKET_KEYS | SPRINT_KEYS:  # named only where seen
            name = self._seen(key, ref) if ref is not None else None
            return SystemValue(value=value, name=name) if name is not None else None
        return SystemValue(value=value, name=None)

    def _seen(self, key: str, ref: uuid.UUID) -> str | None:
        if key in PAGE_KEYS:
            return self.pages.get(ref)
        if key in STATUS_KEYS:
            return self.statuses.get(ref)
        if key in SPRINT_KEYS:
            return self.sprints.get(ref)
        return self.tickets.get(ref)


@dataclass(frozen=True, slots=True)
class MessageView:
    message: Message
    mentions: list[uuid.UUID]
    reactions: list[ReactionSummary]
    author_name: str | None = None
    author_photo: str | None = None  # the picture's tag
    system: SystemEntry | None = None


def _system_body(message: Message) -> dict[str, object] | None:
    """The parameters a system message was written with (`threads.page_timeline`)."""
    if message.kind != MessageKind.SYSTEM:
        return None
    try:
        body = json.loads(message.body_md)
    except ValueError:
        return None
    return body if isinstance(body, dict) and isinstance(body.get("key"), str) else None


def _uuid(value: object) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(value)) if value is not None else None
    except ValueError:
        return None


def _refs(bodies: Sequence[dict[str, object]], keys: frozenset[str]) -> set[uuid.UUID]:
    """The ids that bodies with one of `keys` changed from or to."""
    found: set[uuid.UUID] = set()
    for body in bodies:
        if body["key"] in keys:
            found |= {r for v in (body.get("from"), body.get("to")) if (r := _uuid(v))}
    return found


def _system_entry(
    body: dict[str, object] | None, names: _Names, agents: set[uuid.UUID]
) -> SystemEntry | None:
    if body is None:
        return None
    key = str(body["key"])
    actor = _uuid(body.get("actor"))
    number = body.get("number")
    return SystemEntry(
        key=key,
        actor_id=actor if actor in names.people or actor == SYSTEM_ID else None,
        actor_name=names.people.get(actor) if actor else None,
        number=number if isinstance(number, int) else None,
        old=names.of(key, body.get("from")),
        new=names.of(key, body.get("to")),
        actor_type=_actor_type(actor, agents),
        run_id=_uuid(body.get("run_id")),
        automation_id=_uuid(body.get("automation_id")),
        budget_scope=_scope(body.get("scope")) if key == "run.stopped" else None,
        stop_detail=_detail(body.get("detail")) if key == "run.stopped" else None,
    )


def _actor_type(actor: uuid.UUID | None, agents: set[uuid.UUID]) -> PrincipalType:
    """Who caused an entry: the system (a ticket made from outside, plan M11 task
    15a), an agent or a person."""
    if actor == SYSTEM_ID:
        return PrincipalType.SYSTEM
    return PrincipalType.AGENT if actor in agents else PrincipalType.USER


def _detail(value: object) -> StopDetail | None:
    if value == PERSONAL_CONNECTOR:
        return PERSONAL_CONNECTOR
    return Fault(value) if isinstance(value, str) and value in set(Fault) else None


def _scope(value: object) -> BudgetScope | None:
    return BudgetScope(value) if isinstance(value, str) and value in set(BudgetScope) else None


async def message_views(
    session: AsyncSession, actor: Actor, messages: Sequence[Message]
) -> list[MessageView]:
    ids = [m.id for m in messages]
    mentions = await MentionRepository(session, actor.org_id).of(ids)
    reactions = await ReactionRepository(session, actor.org_id).summaries(ids, actor.principal.id)
    bodies = {m.id: _system_body(m) for m in messages}
    present = [b for b in bodies.values() if b is not None]
    people = {m.author_id for m in messages if m.author_id is not None}
    agents = {
        m.author_id
        for m in messages
        if m.author_id is not None and m.author_type == PrincipalType.AGENT
    }
    people |= {a for b in present if (a := _uuid(b.get("actor"))) not in (None, SYSTEM_ID)}
    people |= _refs(present, PERSON_KEYS)
    people_names = await UserRepository(session).names(actor.org_id, people)
    # Ids on timeline entries that name no person: agents (an agent's change or an
    # agent assignee, plan M6), named with the authors in one look-up.
    agents |= {p for p in people if p not in people_names}
    agent_names = await agent_hooks().names(session, actor.org_id, agents) if agents else {}
    hooks = ticket_hooks()
    tickets = hooks.names(session, actor.org_id, space_ids_with(actor, Action.TICKET_READ))
    numbers = await tickets.numbers(_refs(present, TICKET_KEYS))
    names = _Names(
        people={**agent_names, **people_names},
        statuses=await tickets.status_names(_refs(present, STATUS_KEYS)),
        tickets={ref: hooks.key(number) for ref, number in numbers.items()},
        sprints=await tickets.sprint_names(_refs(present, SPRINT_KEYS)),
        pages=await PageReader(session).titles(actor, _refs(present, PAGE_KEYS)),
    )
    photos = await _photos(session, actor, messages)
    return [
        MessageView(
            m,
            mentions.get(m.id, []),
            reactions.get(m.id, []),
            author_name=_author_name(m, names.people, agent_names),
            author_photo=photos.get(m.author_id) if m.author_id else None,
            system=_system_entry(bodies[m.id], names, set(agent_names)),
        )
        for m in messages
    ]


async def _photos(
    session: AsyncSession, actor: Actor, messages: Sequence[Message]
) -> dict[uuid.UUID, str]:
    """The pictures' tags of the authors, as the team page tells them: to whoever reads
    the directory, to anyone else only their own."""
    authors = {
        m.author_id
        for m in messages
        if m.author_id is not None and m.author_type == PrincipalType.USER
    }
    if not await can(session, actor, Action.DIRECTORY_READ):
        authors &= {actor.principal.id}
    return await UserRepository(session).photo_tags(actor.org_id, authors)


def _author_name(
    message: Message, people: dict[uuid.UUID, str], agents: dict[uuid.UUID, str]
) -> str | None:
    if message.author_id is None:
        return None
    if message.author_type == PrincipalType.AGENT:
        return agents.get(message.author_id)
    return people.get(message.author_id)
