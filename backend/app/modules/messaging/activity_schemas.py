import uuid
from dataclasses import asdict
from datetime import datetime

from pydantic import BaseModel

from app.core.principal import SYSTEM_ID, PrincipalType
from app.modules.messaging.activity_repository import ActivityEntry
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
    `manual`), null once it runs again."""

    id: uuid.UUID
    paused_reason: str | None


class ActivityAccount(BaseModel):
    """The self-registered account a `signup` notification is about (plan M9 task 5b;
    its address: the user administration's waiting accounts); the account is also the
    entry's `author`. `awaiting`: whether it still waits for approval."""

    id: uuid.UUID
    awaiting: bool


class ActivityCalendarEvent(BaseModel):
    """The calendar event an `invitation`, `invite_reply` or `event_reminder` is about
    (plan M10 tasks 4 and 6; its address: `/api/events/{id}`); shown only while the
    person attends it (in full) or, for a reminder, belongs to its space.
    `cancelled`: called off or deleted; `response`: the person's own answer (null when
    she organises it or is not invited); `occurs_at`: the start of the occurrence a
    reminder is about (all-day: its day at 00:00 UTC, the same day everywhere, like
    `starts_at`; null otherwise); `redacted`: a private event she does not
    attend, shown by its times only (`title` null)."""

    id: uuid.UUID
    title: str | None
    starts_at: datetime
    ends_at: datetime
    all_day: bool
    cancelled: bool
    response: str | None
    occurs_at: datetime | None
    redacted: bool


class ActivityCalendarSubscription(BaseModel):
    """The calendar subscription a `calendar_paused` notification is about (plan M10
    task 8b: it failed five times in a row and was paused; its address:
    `/api/calendar-subscriptions/{id}`); shown while the person moderates its space.
    `host`: the address's host; `paused`: whether it is still paused now."""

    id: uuid.UUID
    calendar_id: uuid.UUID
    space_id: uuid.UUID
    host: str
    paused: bool


class ActivityCalendarAccount(BaseModel):
    """The linked calendar's account a `calendar_sync` notification is about (plan M10
    task 13c; its address: `/api/calendar/accounts/{id}`); shown to its person while it
    exists. What holds now: `state` (`active`, `failing`, `needs_reconnect`,
    `paused`), `last_code` (the last failure's code, never text of an answer),
    `conflicts` (kept conflicts, `/api/calendar/conflicts`), `too_large` (links no
    longer read) and `gone` (links whose remote calendar the provider no longer has,
    task 14 review R14-10)."""

    id: uuid.UUID
    provider: str
    state: str
    last_code: str | None
    conflicts: int
    too_large: int
    gone: int


class ActivityEventProposal(BaseModel):
    """The event proposal an `event_proposal` notification is about (plan M10 task 19:
    an agent's run proposed an event to her; its address:
    `/api/calendar/proposals/{id}`); shown to its person while it is open and has not
    expired. Its agent is the entry's `author`."""

    id: uuid.UUID
    title: str
    starts_at: datetime
    ends_at: datetime
    all_day: bool


class ActivityMailbox(BaseModel):
    """The mailbox a `mail_paused` notification is about (plan M11 task 15a; its
    address: `/api/mailboxes/{id}`); shown to its owner, or while the person moderates
    its space (`space_id`; null: her own). `state` as it is now, `last_code` why (a
    `mail.*` code); never the address: `label` is null where it was the address (a
    mailbox connected without a label, review R15a-2)."""

    id: uuid.UUID
    label: str | None
    space_id: uuid.UUID | None
    state: str
    last_code: str | None


class ActivityDriveAccount(BaseModel):
    """The Drive connection a `drive_reconnect` notification is about (plan M11 task 3;
    its address: `/api/drive/accounts/{id}`); shown to its owner, or while the person
    moderates its space (`space_id`; null: her own). `state` as it is now."""

    id: uuid.UUID
    label: str
    space_id: uuid.UUID | None
    state: str


class ActivityOut(BaseModel):
    """A notification: why, where, from whom, and the first 140 characters of the
    message's Markdown. `parent_id`: the thread the message is in (null: top level).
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
                id=n.automation_id, paused_reason=entry.automation_paused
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
            message_id=n.message_id,
            parent_id=entry.parent_id,
            author=author,
            snippet=entry.snippet,
        )


class ActivityCountOut(BaseModel):
    """`open`: not done; `unread`: not done and not read (the badge)."""

    open: int
    unread: int
