"""Pausing an automation by itself (plan M7 decisions 2 and 13), with an activity
entry (reason `automation`, bound to the automation, ids only in its event):

- `owner`: its owner no longer may run it (`standing.owner_may_run`): its owner learns
  of it while active (somebody else may have caused it, e.g. taken the agent out of the
  space the rule watches). At a place in a space also the agent's responsible person and
  the people who manage the space: one of them, or anyone who could make it, may take
  it over (`takeover.py`). In a DM nobody but the owner could, so the responsible person
  hears of it only when the owner no longer acts.
- `failing`: three runs in a row did not end `completed`: its owner learns of it.

Its watchers hear of it (`live.changed`). Called in the transaction that found it
out (the due loop's, a run's end), with the
automation's row locked.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import EventActor, emit
from app.core.principal import Principal
from app.modules.agents.repository import AgentRepository
from app.modules.automations import live
from app.modules.automations.models import Automation, PausedReason
from app.modules.automations.repository import AutomationRepository
from app.modules.messaging.notification_models import NotificationReason
from app.modules.messaging.notification_repository import NotificationRepository
from app.modules.users.repository import UserRepository


async def pause(session: AsyncSession, automation: Automation, reason: PausedReason) -> None:
    repo = AutomationRepository(session, automation.org_id)
    await repo.pause(automation, reason)
    acting = EventActor(automation.org_id, Principal.agent(automation.agent_id))
    await live.changed(session, automation, acting, (await repo.place(automation)).space_id)
    told = await _told(session, repo, automation, reason)
    rows = [(user_id, NotificationReason.AUTOMATION) for user_id in sorted(told)]
    notes = NotificationRepository(session, automation.org_id)
    for notification in await notes.add_for_automation(automation.id, rows):
        await emit(
            session,
            type="notification.created",
            actor=acting,
            space_id=None,
            subject_type="notification",
            subject_id=notification.id,
            payload={
                "notification_id": str(notification.id),
                "conversation_id": None,
                "message_id": None,
                "user_id": str(notification.user_id),
            },
        )


async def _told(
    session: AsyncSession,
    repo: AutomationRepository,
    automation: Automation,
    reason: PausedReason,
) -> set[uuid.UUID]:
    if reason == PausedReason.FAILING:
        return {automation.owner_user_id}
    owner = await UserRepository(session).get_current(automation.org_id, automation.owner_user_id)
    told = {owner.id} if owner is not None and owner.is_active else set()
    place = await repo.place(automation)
    if place.space_id is not None or not told:
        agent = await AgentRepository(session, automation.org_id).get(automation.agent_id)
        assert agent is not None  # the automation goes with its agent
        told.add(agent.responsible_user_id)
    if place.space_id is not None:
        told |= set(await repo.managers(place.space_id))
    return told
