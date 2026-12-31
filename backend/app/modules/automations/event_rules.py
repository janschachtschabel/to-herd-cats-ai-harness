"""Event rules at work (plan M7 decisions 8 and 9): what an event does to the active
rules of its kind in its space (`on_event`, from the outbox handler, in the delivery's
transaction), and what the due loop does at a quiet time's end (`fire_waiting`).

For each rule (its row locked, in a fixed order):

1. An event one of its own runs caused starts nothing: a rule never reacts to its own
   effects, whatever object they are about (an agent keeping a wiki would wake itself).
   A changed page starts nothing either when any run of the rule's own agent changed it.
2. Its filters (`ticket.created`: a tag, a kind) are read on the ticket as it is now; a
   rule about messages (`message.posted`) hears its own channel, one in a DM those of the
   space it watches or the one it names. An agent that keeps a space's wiki hears
   nothing of the space's page for loose files (what one attaches to the AI chat or
   puts down among the files): those are no sources.
3. An event about an object the rule's run could not read at its place is not taken
   in (`event_sight.py`): nothing of it reaches the place or the log.
4. The event is taken in once (`automation_event`, keyed by rule and event): an event
   handed over again does nothing more.
5. Depth: an event a run caused gives a run one step further down that run's chain
   (`chain_depth` + 1, counting handovers and events together); past
   `MAX_CHAIN_DEPTH` the term is logged `skipped_depth` and starts nothing.
6. Quiet time: within `quiet_seconds` of the rule's last term the event waits; the
   rule's `next_due_at` becomes the quiet time's end, when the due loop fires every
   waiting event as one term. A kind of `COLLECTED` (a page or an event is usually
   changed several times in a row; files come together, and are converted first) always
   waits: the rule is due a quiet time after
   the first event. Otherwise the term fires now, with the events still
   waiting (a due loop running late). The term's checks are those of any term
   (`term.fire`); a run is told the kind, the count and the ids of the newest
   MAX_OBJECTS objects, counted in SQL and copied to the term's row as it fires
   (`runs.assignment` reads the copy). A new quiet time starts with every term.
   A kind of `COLLECTED` comes in turns, as each object is work of its own: a run is told
   of those that wait longest, MAX_OBJECTS or as many as `_a_turn` says, and takes their
   events alone; the others go on waiting and the rule is due again a quiet time later.
7. Only a term that starts a run takes waiting events. Skipped (the previous run
   still open, a budget reached, the agent paused, the place closed), they go on
   waiting and the rule looks again a quiet time later, after a budget not before the
   next UTC day; the same skip is logged once (`term.fire`). What waits stays bounded:
   the newest MAX_WAITING, and none longer than its retention
   (`UpkeepRepository.delete_waiting_too_long`). A paused rule keeps what waited, too,
   but takes in nothing new.

Times come from the caller ("now"): the handler's clock, the due loop's.
"""

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from uuid_utils.compat import uuid7

from app.core.outbox import Event
from app.modules.agents.run_models import MAX_CHAIN_DEPTH
from app.modules.ai.budgets import utc_day
from app.modules.automations import event_sight, live
from app.modules.automations.event_models import MAX_OBJECTS, MAX_WAITING, EventNote
from app.modules.automations.event_repository import Cause, EventRuleRepository
from app.modules.automations.models import Automation, EventType, FiringOutcome
from app.modules.automations.repository import AutomationRepository
from app.modules.automations.term import Fired, fire
from app.modules.calendars import event_writes as calendar_events
from app.modules.wiki_care.repository import CareRepository

_OF_OTHER_NAMES = frozenset({EventType.CALENDAR_CHANGED, EventType.MESSAGE_POSTED})
# The outbox events the rules listen to, and the kind of rule each concerns.
SOURCES: dict[str, EventType] = {
    **{kind.value: kind for kind in EventType if kind not in _OF_OTHER_NAMES},
    calendar_events.CREATED: EventType.CALENDAR_CHANGED,
    calendar_events.UPDATED: EventType.CALENDAR_CHANGED,
    "message.created": EventType.MESSAGE_POSTED,
}
COLLECTED = frozenset(
    {EventType.PAGE_CHANGED, EventType.CALENDAR_CHANGED, EventType.ATTACHMENT_UPLOADED}
)
# How many objects a run takes at once, where that is less than MAX_OBJECTS: files are read
# to the end, one by one. A page may be a source for the agent that keeps the space's wiki.
A_TURN = {EventType.ATTACHMENT_UPLOADED: 4}
SOURCES_A_TURN = 4
# Ids of a payload that are no object a run is told of.
NOT_OBJECTS = frozenset({"conversation_id", "run_id"})


async def on_event(session: AsyncSession, event: Event, now: datetime) -> list[str]:
    """What the event did to the rules: the outcome of each term it fired now (for
    the metric; a run started, a skip, a pause)."""
    kind = SOURCES.get(event.type)
    if kind is None or event.space_id is None or _says_nothing(event):
        return []
    repo = EventRuleRepository(session, event.org_id)
    rules = await repo.rules_for(kind, event.space_id)
    if not rules:
        return []
    cause = await repo.cause(event.run_id) if event.run_id is not None else None
    depth = cause.depth + 1 if cause is not None else 0
    fired = [await _take(session, repo, rule, event, cause, depth, now) for rule in rules]
    return [label for label in fired if label is not None]


async def _take(
    session: AsyncSession,
    repo: EventRuleRepository,
    rule: Automation,
    event: Event,
    cause: Cause | None,
    depth: int,
    now: datetime,
) -> str | None:
    """The outcome of the term the event fired now; None: it fired none."""
    if cause is not None and (
        cause.automation_id == rule.id
        or (rule.event_type == EventType.PAGE_CHANGED and cause.agent_id == rule.agent_id)
    ):
        return None
    if not await _matches(repo, rule, event) or not await event_sight.may_tell(
        session, rule, event
    ):
        return None
    if not await repo.take(rule, event.id, event.subject_id, _ids(event), depth, now):
        return None
    if depth > MAX_CHAIN_DEPTH:
        due_at = await repo.free_term(rule.id, now)
        firing_id = uuid7()
        automations = AutomationRepository(session, rule.org_id)
        outcome = FiringOutcome.SKIPPED_DEPTH
        await automations.log(rule, due_at, now, outcome, firing_id=firing_id)
        await live.fired(session, rule)
        await repo.assign(rule.id, firing_id, only=event.id)
        return outcome.value
    if rule.event_type in COLLECTED:
        if rule.next_due_at is None:
            assert rule.quiet_seconds is not None
            first = now + timedelta(seconds=rule.quiet_seconds)
            rule.next_due_at = max(first, rule.quiet_until or first)
            await session.flush()
        return None
    if rule.quiet_until is not None and now < rule.quiet_until:
        if rule.next_due_at is None:
            rule.next_due_at = rule.quiet_until
            await session.flush()
        return None
    fired = await _fire(session, repo, rule, await repo.free_term(rule.id, now), now)
    return None if fired.again else fired.label


async def fire_waiting(session: AsyncSession, rule: Automation, now: datetime) -> Fired | None:
    """The waiting events of a rule whose quiet time ended, as one term (the rule is
    locked by the due loop); None: none waited, or the rule is held up as before."""
    repo = EventRuleRepository(session, rule.org_id)
    assert rule.next_due_at is not None
    count, _ = await repo.waiting(rule.id)
    if not count:
        rule.next_due_at = None
        await session.flush()
        return None
    due_at = await repo.free_term(rule.id, rule.next_due_at)
    fired = await _fire(session, repo, rule, due_at, now)
    return None if fired.again else fired


async def _fire(
    session: AsyncSession,
    repo: EventRuleRepository,
    rule: Automation,
    due_at: datetime,
    now: datetime,
) -> Fired:
    assert rule.event_type is not None  # an event rule
    kind = EventType(rule.event_type)
    in_turns = kind in COLLECTED
    objects = await repo.objects(rule.id, await _a_turn(session, rule, kind), oldest=in_turns)
    turn = objects if in_turns else None  # None: every waiting event
    count, depth = await repo.waiting(rule.id, turn)
    note = EventNote(kind, count, objects)
    fired = await fire(session, rule, due_at, now, chain_depth=depth, event=note)
    if fired.outcome is None:  # paused: the events wait for it to run again
        rule.next_due_at = due_at
        await session.flush()
        return fired
    assert rule.quiet_seconds is not None
    rule.quiet_until = now + timedelta(seconds=rule.quiet_seconds)
    if fired.outcome == FiringOutcome.STARTED:
        assert fired.firing_id is not None
        await repo.assign(rule.id, fired.firing_id, about=turn)
        await repo.keep_newest_waiting(rule.id, MAX_WAITING)
        left, _ = await repo.waiting(rule.id)
        rule.next_due_at = rule.quiet_until if left else None
    else:
        await repo.keep_newest_waiting(rule.id, MAX_WAITING)
        rule.next_due_at = rule.quiet_until
        if fired.outcome == FiringOutcome.SKIPPED_BUDGET:
            _, next_day = utc_day(now)
            rule.next_due_at = max(rule.next_due_at, next_day)
    await session.flush()
    return fired


async def _a_turn(session: AsyncSession, rule: Automation, kind: EventType) -> int:
    if kind == EventType.PAGE_CHANGED:
        kept = await CareRepository(session, rule.org_id).spaces_of(rule.agent_id)
        return SOURCES_A_TURN if rule.watch_space_id in kept else MAX_OBJECTS
    return A_TURN.get(kind, MAX_OBJECTS)


def _says_nothing(event: Event) -> bool:
    """An update of a calendar's event that names no field and no occurrence (a linked
    calendar was brought in step) changed nothing; a timeline's entry is no message; a ticket
    made of a machine's answer by mail wakes nobody."""
    if event.payload.get("system") or event.payload.get("automatic"):
        return True
    if event.type != calendar_events.UPDATED:
        return False
    return not event.payload.get("fields") and not event.payload.get("overrides")


async def _matches(repo: EventRuleRepository, rule: Automation, event: Event) -> bool:
    if rule.event_type == EventType.MESSAGE_POSTED:
        said_in = str(event.payload["conversation_id"])
        listens = rule.filter_conversation_id if rule.watch_space_id else rule.conversation_id
        return listens is None or said_in == str(listens)
    if rule.event_type in (EventType.ATTACHMENT_UPLOADED, EventType.PAGE_CHANGED):
        assert event.space_id is not None  # `on_event`
        page_id = uuid.UUID(event.payload["page_id"])
        care = CareRepository(repo.session, rule.org_id)
        return not await care.lies_loose(rule.agent_id, event.space_id, page_id)
    if rule.event_type != EventType.TICKET_CREATED:
        return True
    if rule.filter_ticket_kind is not None:
        if await repo.ticket_kind(event.subject_id) != rule.filter_ticket_kind:
            return False
    if rule.filter_tag_id is not None:
        return await repo.tagged(event.subject_id, rule.filter_tag_id)
    return True


def _ids(event: Event) -> dict[str, Any]:
    """The ids of the event's payload a run may be told (never anything else); a
    calendar's event by its own id, as `read_event` takes it; a message with its channel
    and its thread's first message, as `read_channel` takes them."""
    if event.subject_type == "calendar_event":
        return {"event_id": str(event.subject_id), "calendar_id": event.payload["calendar_id"]}
    if event.type == "message.created":
        said = event.payload
        return {
            "channel_id": said["conversation_id"],
            "message_id": said["message_id"],
            "thread_id": said.get("parent_id") or said["message_id"],
        }
    return {
        key: value
        for key, value in event.payload.items()
        if key.endswith("_id") and key not in NOT_OBJECTS and isinstance(value, str)
    }
