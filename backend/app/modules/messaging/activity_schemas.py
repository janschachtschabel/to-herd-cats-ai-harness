import uuid
from dataclasses import asdict
from datetime import datetime

from pydantic import BaseModel

from app.core.principal import SYSTEM_ID, PrincipalType
from app.modules.messaging.activity_repository import ActivityEntry
from app.modules.messaging.activity_subjects import (
    ActivityCalendarAccount,
    ActivityCalendarEvent,
    ActivityCalendarSubscription,
    ActivityDriveAccount,
    ActivityEventProposal,
    ActivityMailbox,
    ActivityPage,
)
from app.modules.messaging.models import ConversationKind
from app.modules.messaging.notification_models import NotificationReason


class ActivityConversation(BaseModel):
    """`name` is null for a direct message and a page or ticket thread; `page_id` names
    a page thread's page, `ticket_number` a ticket thread's ticket (null for other
    kinds; the ticket's address is `/tickets/<number>`)."""

    id: uuid.UUID
    kind: ConversationKind
    name: str | None
    space_id: uuid.UUID | None
    page_id: uuid.UUID | None
    ticket_number: int | None


class ActivityAuthor(BaseModel):
    type: PrincipalType
    id: uuid.UUID
    name: str


class ActivityProposal(BaseModel):
    """The proposal a notification is about when it has no thread to point at (a new
    page at the top level; its address: the space's proposals)."""

    id: uuid.UUID
    space_id: uuid.UUID


class ActivitySkillProposal(BaseModel):
    """The skill proposal a notification is about (a skill has no thread; its address:
    `/api/skill-proposals/{id}`); `space_id` none: organisation-wide."""

    id: uuid.UUID
    space_id: uuid.UUID | None


class ActivityAutomation(BaseModel):
    """The automation a notification is about (it was paused: plan M7); its agent is
    the entry's `author`; `paused_reason` why it is paused now (`owner`, `failing`,
    `manual`), null once it runs again; `agent_lost_space`: `owner`, as its agent does not
    read the space it watches."""

    id: uuid.UUID
    paused_reason: str | None
    agent_lost_space: bool


class ActivityAccount(BaseModel):
    """The self-registered account a `signup` notification is about (plan M9 task 5b;
    its address: the user administration's waiting accounts); the account is also the
    entry's `author`. `awaiting`: whether it still waits for approval."""

    id: uuid.UUID
    awaiting: bool


class ActivityOut(BaseModel):
    """A notification: why, where, from whom, and the first 140 characters of the
    message's Markdown (a mention or link that begins there goes to its end).
    `parent_id`: the thread the message is in (null: top level).
    `read_at`/`done_at`: null until marked. An `assignment` points at a timeline entry:
    `author` is who assigned, `snippet` is empty. A `proposal` for a new page at the top
    level has no conversation and no message, but `proposal` (plan M6); a
    `skill_proposal` has `skill_proposal` instead (plan M6 task 9), an `automation`
    the automation (plan M7), a `signup` the waiting account (plan M9), an
    `invitation`, `invite_reply` or `event_reminder` the calendar event (plan M10), a
    `calendar_paused` the calendar subscription, a `calendar_sync` the linked
    calendar's account, an `event_proposal` the proposal, a `drive_reconnect` the Drive
    connection, a `mail_paused` the mailbox; `author` may be an agent (`type`) or, for a
    mail posted into a ticket's thread (plan M11 task 15a), the installation
    (`type` `system`, its name `system`, worded by the client)."""

    id: uuid.UUID
    reason: NotificationReason
    created_at: datetime
    read_at: datetime | None
    done_at: datetime | None
    conversation: ActivityConversation | None
    message_id: uuid.UUID | None
    proposal: ActivityProposal | None = None
    skill_proposal: ActivitySkillProposal | None = None
    automation: ActivityAutomation | None = None
    account: ActivityAccount | None = None
    calendar_event: ActivityCalendarEvent | None = None
    calendar_subscription: ActivityCalendarSubscription | None = None
    calendar_account: ActivityCalendarAccount | None = None
    event_proposal: ActivityEventProposal | None = None
    drive_account: ActivityDriveAccount | None = None
    mailbox: ActivityMailbox | None = None
    page: ActivityPage | None = None
    parent_id: uuid.UUID | None
    author: ActivityAuthor | None
    snippet: str

    @classmethod
    def of(cls, entry: ActivityEntry) -> "ActivityOut":
        n = entry.notification
        author = None
        if entry.author_id is not None and entry.author_name is not None:
            kind = PrincipalType(entry.author_type or PrincipalType.USER)
            author = ActivityAuthor(type=kind, id=entry.author_id, name=entry.author_name)
        elif entry.author_type == PrincipalType.SYSTEM and n.message_id is not None:
            author = ActivityAuthor(type=PrincipalType.SYSTEM, id=SYSTEM_ID, name="system")
        conversation = None
        if n.conversation_id is not None and entry.conversation_kind is not None:
            conversation = ActivityConversation(
                id=n.conversation_id,
                kind=entry.conversation_kind,
                name=entry.conversation_name,
                space_id=entry.space_id,
                page_id=entry.page_id,
                ticket_number=entry.ticket_number,
            )
        proposal = None
        if n.proposal_id is not None and n.space_id is not None:
            proposal = ActivityProposal(id=n.proposal_id, space_id=n.space_id)
        skill_proposal = None
        if n.skill_proposal_id is not None:
            skill_proposal = ActivitySkillProposal(id=n.skill_proposal_id, space_id=n.space_id)
        automation = None
        if n.automation_id is not None:
            automation = ActivityAutomation(
                id=n.automation_id,
                paused_reason=entry.automation_paused,
                agent_lost_space=entry.agent_lost_space,
            )
        account = None
        if n.account_id is not None:
            account = ActivityAccount(id=n.account_id, awaiting=bool(entry.account_awaiting))
        event = entry.calendar_event
        calendar_event = None
        if event is not None:
            calendar_event = ActivityCalendarEvent(
                id=event.id,
                title=event.title,
                starts_at=event.starts_at,
                ends_at=event.ends_at,
                all_day=event.all_day,
                cancelled=event.cancelled,
                response=event.response,
                occurs_at=event.occurs_at,
                redacted=event.redacted,
            )
        found = entry.calendar_subscription
        subscription = None
        if found is not None:
            subscription = ActivityCalendarSubscription(
                id=found.id,
                calendar_id=found.calendar_id,
                space_id=found.space_id,
                host=found.host,
                paused=found.paused,
            )
        account_entry = entry.calendar_account
        calendar_account = None
        if account_entry is not None:
            calendar_account = ActivityCalendarAccount(
                id=account_entry.id,
                provider=account_entry.provider,
                state=account_entry.state,
                last_code=account_entry.last_code,
                conflicts=account_entry.conflicts,
                too_large=account_entry.too_large,
                gone=account_entry.gone,
            )
        found_proposal = entry.event_proposal
        event_proposal = None
        if found_proposal is not None:
            event_proposal = ActivityEventProposal(
                id=found_proposal.id,
                title=found_proposal.title,
                starts_at=found_proposal.starts_at,
                ends_at=found_proposal.ends_at,
                all_day=found_proposal.all_day,
            )
        return cls(
            id=n.id,
            reason=n.reason,
            created_at=n.created_at,
            read_at=n.read_at,
            done_at=n.done_at,
            conversation=conversation,
            proposal=proposal,
            skill_proposal=skill_proposal,
            automation=automation,
            account=account,
            calendar_event=calendar_event,
            calendar_subscription=subscription,
            calendar_account=calendar_account,
            event_proposal=event_proposal,
            drive_account=(
                ActivityDriveAccount(**asdict(entry.drive_account)) if entry.drive_account else None
            ),
            mailbox=ActivityMailbox(**asdict(entry.mailbox)) if entry.mailbox else None,
            page=ActivityPage(**asdict(entry.page)) if entry.page else None,
            message_id=n.message_id,
            parent_id=entry.parent_id,
            author=author,
            snippet=entry.snippet,
        )


class ActivityCountOut(BaseModel):
    """`open`: not done; `unread`: not done and not read (the badge)."""

    open: int
    unread: int
