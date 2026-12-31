"""Who may make an automation, and where (plan M7 decisions 3 and 12): the place as the
API names it, found for the person who will own it, and the rules for making one
there. The same rules hold when its owner changes it (`service.update`).

- The agent: one the person may address (`ai.use`, not a draft, a personal agent only
  its owner's; else 404 `agent.not_found`).
- The place: the person's DM with the agent (opened if new); a channel the person
  sees (404 `conversation.not_found`); a ticket's thread by the ticket's number
  (404 `ticket.not_found`; the thread is opened if the ticket has none yet).
- In a channel or a ticket's thread the agent must be a member of the space (422
  `automation.agent_not_member`, a personal agent
  `automation.personal_agent_not_member`: it is one only of its owner's personal space). Then
  `standing.may_own`: the person may post there, and for an event rule manage the space
  (`space.manage`) (403 `automation.not_allowed`).
- An event rule in the DM names the space it listens to, one anywhere else none (422
  `automation.invalid_place`); the person reads that space as anyone does (404
  `space.not_found`), and so does the agent (422 as above; `watchable.py` lists them).
- A tag filter names a system tag or one of the space listened to (422
  `automation.invalid_filter`).
- A rule about messages stands in the channel it listens to, or in the DM; not in a
  ticket's thread (422 `automation.invalid_place`). In the DM it may name one channel of
  the watched space that the person sees (else 422 `automation.invalid_filter`).
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.errors import Forbidden, NotFound, ValidationFailed
from app.modules.agents.models import Agent
from app.modules.agents.repository import AgentRepository
from app.modules.automations.manage_repository import ManageRepository
from app.modules.automations.models import AutomationKind, EventType
from app.modules.automations.schedule import Planned
from app.modules.automations.schemas import ChannelPlaceIn, DmPlaceIn, TicketPlaceIn
from app.modules.automations.standing import may_own, person_reads
from app.modules.messaging.dms import DmService
from app.modules.messaging.models import Conversation, ConversationKind
from app.modules.messaging.visibility import ConversationReader, conversation_not_found
from app.modules.tickets.base import readable, ticket_repository
from app.modules.tickets.thread_repository import TicketThreadRepository

PlaceIn = DmPlaceIn | ChannelPlaceIn | TicketPlaceIn


async def find(session: AsyncSession, actor: Actor, agent: Agent, place: PlaceIn) -> Conversation:
    """The conversation the place names, as the person may see it."""
    if isinstance(place, DmPlaceIn):
        return (await DmService(session).open(actor, [], agent_id=agent.id)).conversation
    if isinstance(place, ChannelPlaceIn):
        conversation = await ConversationReader(session).readable(actor, place.conversation_id)
        if conversation.kind != ConversationKind.CHANNEL:
            raise conversation_not_found()
        return conversation
    repo = ticket_repository(session, actor)
    ticket = await readable(session, actor, repo, place.ticket_number)
    return await TicketThreadRepository(session, actor.org_id).thread_for(ticket)


def _not_a_reader(agent: Agent) -> ValidationFailed:
    """What helps differs: a personal agent can be added to no space."""
    kind = "agent" if agent.owner_user_id is None else "personal_agent"
    return ValidationFailed(code=f"automation.{kind}_not_member")


async def check(
    session: AsyncSession,
    actor: Actor,
    agent: Agent,
    place: Conversation,
    planned: Planned,
) -> None:
    """The person may own an automation of this kind of the agent at the place."""
    in_space = place.kind != ConversationKind.DM
    watched: uuid.UUID | None = planned.columns["watch_space_id"]
    if planned.kind == AutomationKind.EVENT and in_space == (watched is not None):
        raise ValidationFailed(code="automation.invalid_place")
    if watched is not None:
        if not await person_reads(session, actor, watched):
            raise NotFound(code="space.not_found")
        if watched not in await AgentRepository(session, actor.org_id).roles(agent.id):
            raise _not_a_reader(agent)
    if in_space:
        assert place.space_id is not None
        members = await AgentRepository(session, actor.org_id).member_space_ids(agent.id)
        if place.space_id not in members:
            raise _not_a_reader(agent)
    if not await may_own(session, actor, agent, place, planned.kind, watched):
        raise Forbidden(code="automation.not_allowed")
    if planned.kind != AutomationKind.EVENT:
        return
    if planned.columns["event_type"] == EventType.MESSAGE_POSTED:
        await _check_channel(session, actor, place, watched, planned)
    listens_to = watched or place.space_id
    assert listens_to is not None
    tag_id: uuid.UUID | None = planned.columns["filter_tag_id"]
    repo = ManageRepository(session, actor.org_id)
    if tag_id is not None and not await repo.tag_fits(tag_id, listens_to):
        raise ValidationFailed(code="automation.invalid_filter")


async def _check_channel(
    session: AsyncSession,
    actor: Actor,
    place: Conversation,
    watched: uuid.UUID | None,
    planned: Planned,
) -> None:
    if place.kind not in (ConversationKind.DM, ConversationKind.CHANNEL):
        raise ValidationFailed(code="automation.invalid_place")
    channel_id: uuid.UUID | None = planned.columns["filter_conversation_id"]
    if channel_id is None:
        return
    invalid = ValidationFailed(code="automation.invalid_filter")
    try:
        channel = await ConversationReader(session).readable(actor, channel_id)
    except NotFound:
        raise invalid from None
    if channel.kind != ConversationKind.CHANNEL or channel.space_id != watched:
        raise invalid
