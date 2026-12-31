"""The SQL of event rules (plan M7 decisions 8 and 9), scoped by the event's
organisation."""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import Select, Text, cast, delete, exists, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.run_models import Run
from app.modules.automations.event_models import AutomationEvent
from app.modules.automations.models import (
    Automation,
    AutomationFiring,
    AutomationKind,
    AutomationState,
)
from app.modules.calendars.event_models import CalendarEvent, EventVisibility
from app.modules.calendars.models import Calendar
from app.modules.messaging.models import Conversation, ConversationKind, Message, MessageKind
from app.modules.tags.models import SubjectType, Tagging
from app.modules.tickets.models import WorkItem

TICK = timedelta(microseconds=1)


@dataclass(frozen=True, slots=True)
class Cause:
    """The run whose step caused an event: its chain's depth, its automation and agent."""

    depth: int
    automation_id: uuid.UUID | None
    agent_id: uuid.UUID


class EventRuleRepository:
    def __init__(self, session: AsyncSession, org_id: uuid.UUID) -> None:
        self.session = session
        self.org_id = org_id

    async def rules_for(self, event_type: str, space_id: uuid.UUID) -> list[Automation]:
        """The active rules of `event_type` that listen to the space (the one they
        watch, else their place's), locked until
        the transaction ends (in a fixed order, so two events never deadlock)."""
        stmt = (
            select(Automation)
            .join(Conversation, Conversation.id == Automation.conversation_id)
            .where(
                Automation.org_id == self.org_id,
                Automation.kind == AutomationKind.EVENT,
                Automation.state == AutomationState.ACTIVE,
                Automation.event_type == event_type,
                Conversation.org_id == self.org_id,
                func.coalesce(Automation.watch_space_id, Conversation.space_id) == space_id,
            )
            .order_by(Automation.id)
            .with_for_update(of=Automation)
            .execution_options(populate_existing=True)
        )
        return list((await self.session.scalars(stmt)).all())

    async def cause(self, run_id: uuid.UUID) -> Cause | None:
        run = await self.session.scalar(
            select(Run).where(Run.org_id == self.org_id, Run.id == run_id)
        )
        if run is None:
            return None
        return Cause(run.chain_depth, run.automation_id, run.agent_id)

    async def tagged(self, ticket_id: uuid.UUID, tag_id: uuid.UUID) -> bool:
        stmt = select(
            exists().where(
                Tagging.org_id == self.org_id,
                Tagging.subject_type == SubjectType.TICKET,
                Tagging.subject_id == ticket_id,
                Tagging.tag_id == tag_id,
            )
        )
        return bool(await self.session.scalar(stmt))

    async def ticket_kind(self, ticket_id: uuid.UUID) -> str | None:
        stmt = select(WorkItem.kind).where(WorkItem.org_id == self.org_id, WorkItem.id == ticket_id)
        return await self.session.scalar(stmt)

    async def take(
        self,
        rule: Automation,
        event_id: uuid.UUID,
        subject_id: uuid.UUID,
        ids: dict[str, Any],
        depth: int,
        now: datetime,
    ) -> bool:
        """The event, waiting with the rule since `now`; False: the rule had it
        already."""
        stmt = (
            insert(AutomationEvent)
            .values(
                org_id=self.org_id,
                automation_id=rule.id,
                event_id=event_id,
                subject_id=subject_id,
                ids=ids,
                depth=depth,
                taken_at=now,
            )
            .on_conflict_do_nothing(index_elements=["automation_id", "event_id"])
            .returning(AutomationEvent.event_id)
        )
        return await self.session.scalar(stmt) is not None

    async def waiting(
        self, automation_id: uuid.UUID, about: list[dict[str, str]] | None = None
    ) -> tuple[int, int]:
        """How many events wait with the rule (of the objects `about` alone, if named), and
        the deepest chain among them (0, 0: none), counted in SQL."""
        stmt = select(func.count(), func.coalesce(func.max(AutomationEvent.depth), 0)).where(
            AutomationEvent.org_id == self.org_id,
            AutomationEvent.automation_id == automation_id,
            AutomationEvent.firing_id.is_(None),
        )
        if about is not None:
            stmt = stmt.where(AutomationEvent.ids.in_(about))
        count, depth = (await self.session.execute(stmt)).one()
        return int(count), int(depth)

    async def objects(
        self, automation_id: uuid.UUID, limit: int, *, oldest: bool
    ) -> list[dict[str, str]]:
        """The ids of up to `limit` objects of the waiting events, each once: the newest
        first, or those that wait longest (event ids are uuid7: their text sorts as they
        were made)."""
        made = cast(AutomationEvent.event_id, Text)
        stmt = (
            select(AutomationEvent.ids)
            .where(
                AutomationEvent.org_id == self.org_id,
                AutomationEvent.automation_id == automation_id,
                AutomationEvent.firing_id.is_(None),
            )
            .group_by(AutomationEvent.ids)
            .order_by(func.min(made).asc() if oldest else func.max(made).desc())
            .limit(limit)
        )
        return [dict(ids) for ids in await self.session.scalars(stmt)]

    async def tells_event(
        self, event_id: uuid.UUID, spaces: Select[uuid.UUID], among: Select[uuid.UUID]
    ) -> bool:
        """Whether a calendar's event may be told: it is there, not private, in a
        calendar not archived of a space in both `spaces` and `among`."""
        stmt = (
            select(CalendarEvent.id)
            .join(Calendar, Calendar.id == CalendarEvent.calendar_id)
            .where(
                CalendarEvent.org_id == self.org_id,
                CalendarEvent.id == event_id,
                CalendarEvent.deleted_at.is_(None),
                CalendarEvent.visibility != EventVisibility.PRIVATE,
                Calendar.archived_at.is_(None),
                CalendarEvent.space_id.in_(spaces),
                CalendarEvent.space_id.in_(among),
            )
        )
        return await self.session.scalar(stmt) is not None

    async def tells_message(
        self,
        message_id: uuid.UUID,
        agent_id: uuid.UUID,
        spaces: Select[uuid.UUID],
        among: Select[uuid.UUID],
    ) -> bool:
        """Whether a message may be told: a person's, still there, in a channel not
        archived of a space in both `spaces` and `among`, and none that started a run of
        `agent_id` by itself (it mentioned the agent)."""
        asked = exists().where(
            Run.org_id == self.org_id,
            Run.trigger_message_id == Message.id,
            Run.agent_id == agent_id,
        )
        stmt = (
            select(Message.id)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .where(
                Message.org_id == self.org_id,
                Message.id == message_id,
                Message.kind == MessageKind.HUMAN,
                Message.deleted_at.is_(None),
                Conversation.kind == ConversationKind.CHANNEL,
                Conversation.archived_at.is_(None),
                Conversation.space_id.in_(spaces),
                Conversation.space_id.in_(among),
                ~asked,
            )
        )
        return await self.session.scalar(stmt) is not None

    async def forget_waiting(self, automation_id: uuid.UUID) -> None:
        """The rule listens to something else now: what waited goes."""
        await self.session.execute(
            delete(AutomationEvent).where(
                AutomationEvent.org_id == self.org_id,
                AutomationEvent.automation_id == automation_id,
                AutomationEvent.firing_id.is_(None),
            )
        )

    async def keep_newest_waiting(self, automation_id: uuid.UUID, limit: int) -> None:
        """Only the newest `limit` waiting events stay with the rule."""
        older = (
            select(AutomationEvent.event_id)
            .where(
                AutomationEvent.org_id == self.org_id,
                AutomationEvent.automation_id == automation_id,
                AutomationEvent.firing_id.is_(None),
            )
            .order_by(cast(AutomationEvent.event_id, Text).desc())
            .offset(limit)
        )
        await self.session.execute(
            delete(AutomationEvent).where(
                AutomationEvent.org_id == self.org_id,
                AutomationEvent.automation_id == automation_id,
                AutomationEvent.event_id.in_(older),
            )
        )

    async def assign(
        self,
        automation_id: uuid.UUID,
        firing_id: uuid.UUID,
        *,
        only: uuid.UUID | None = None,
        about: list[dict[str, str]] | None = None,
    ) -> None:
        """The waiting events (or only the event `only`, those of the objects `about`) were
        taken by the term."""
        stmt = update(AutomationEvent).where(
            AutomationEvent.org_id == self.org_id,
            AutomationEvent.automation_id == automation_id,
            AutomationEvent.firing_id.is_(None),
        )
        if only is not None:
            stmt = stmt.where(AutomationEvent.event_id == only)
        if about is not None:
            stmt = stmt.where(AutomationEvent.ids.in_(about))
        await self.session.execute(stmt.values(firing_id=firing_id))

    async def free_term(self, automation_id: uuid.UUID, at: datetime) -> datetime:
        """`at`, or just after the rule's latest term if that is not earlier (a term is
        logged once: `uq_automation_firing_term`); the rule's row is locked."""
        stmt = select(func.max(AutomationFiring.due_at)).where(
            AutomationFiring.org_id == self.org_id,
            AutomationFiring.automation_id == automation_id,
        )
        latest = await self.session.scalar(stmt)
        return at if latest is None or latest < at else latest + TICK
