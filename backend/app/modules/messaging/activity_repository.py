"""The SQL of a person's activity view (writing notifications:
`notification_repository.py`; the condition of who sees one: `activity_sight.py`).

The activity view filters in SQL: only the person's own notifications, only those
whose conversation the person may see now (`visible_conversations`), and only for
messages that are not deleted. A notification from a conversation gone from view
disappears from the list, the counters and the marking routes at once. A notification
bound to a proposal instead (a new page at the top level, which has no thread; plan
M6 task 6) is seen while the person may edit pages in its space (who sees proposals);
one bound to a skill proposal (plan M6 task 9) while the person sees the proposal
(`skills/sight.py`, the rule its routes use). One bound to an automation (it was
paused, plan M7) is seen while the automation exists and the person may still see
it (`automations/sight.py`: its owner, its agent's responsible person, a manager of
its place's space, `agent.manage`): it names only the automation, its agent and why
it is paused now. One bound to an account awaiting approval (plan M9 task 5b) is
seen while the person holds `user.manage`; the account is its author, and whether
it still waits comes with it. One bound to a calendar event (plan M10 task 4) is seen
while the person attends that event row, a reminder also while she belongs to its
space (`activity_calendar.py`). One bound to a calendar subscription (it was paused,
plan M10 task 8b) is seen while the person moderates its space
(`activity_subscriptions.py`); one bound to a linked calendar's account (plan M10 task
13c) by its person while the account exists (`activity_sync.py`); one bound to an event
proposal (plan M10 task 19) by its person while it is open (`activity_proposals.py`);
one bound to a Drive connection (plan M11 task 3) by its owner or while she moderates
its space (`activity_drive.py`), and likewise one bound to a mailbox (plan M11 task
15a, `activity_mail.py`); one about a watched page while the page is published in a space
she belongs to (`activity_pages.py`). Only reasons this
release knows are listed (a later release may write others, plan M10 decision 7).
"""

import uuid
from dataclasses import dataclass, replace

from sqlalchemy import (
    ColumnElement,
    Select,
    String,
    Uuid,
    and_,
    case,
    cast,
    func,
    literal,
    or_,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.automations.sight import AutomationSight
from app.modules.messaging import (
    activity_calendar,
    activity_drive,
    activity_mail,
    activity_pages,
    activity_proposals,
    activity_subscriptions,
    activity_sync,
)
from app.modules.messaging.activity_calendar import EventEntry
from app.modules.messaging.activity_drive import DriveEntry
from app.modules.messaging.activity_mail import MailEntry
from app.modules.messaging.activity_pages import PageEntry
from app.modules.messaging.activity_proposals import ProposalEntry
from app.modules.messaging.activity_sight import (
    AUTOMATION,
    KNOWN,
    PROPOSAL,
    SKILL_PROPOSAL,
    Viewer,
    mine,
)
from app.modules.messaging.activity_subscriptions import SubscriptionEntry
from app.modules.messaging.activity_sync import AccountEntry
from app.modules.messaging.models import Conversation, ConversationKind, Message, MessageKind
from app.modules.messaging.notification_models import Notification
from app.modules.messaging.repository import ConversationScope
from app.modules.messaging.snippets import LOADED_CHARS, start_of
from app.modules.messaging.ticket_hooks import ticket_hooks
from app.modules.skills.sight import SkillProposalSight
from app.modules.users.models import User

__all__ = ["KNOWN", "ActivityEntry", "ActivityRepository"]


@dataclass(frozen=True, slots=True)
class ActivityEntry:
    notification: Notification
    conversation_kind: ConversationKind | None  # None: bound to a proposal
    conversation_name: str | None
    space_id: uuid.UUID | None
    page_id: uuid.UUID | None  # a page thread's page
    ticket_number: int | None  # a ticket thread's ticket
    parent_id: uuid.UUID | None  # the thread the message is in, if any
    author_id: uuid.UUID | None
    author_name: str | None  # a person's; an agent's is named by the service
    snippet: str  # the start of the message's Markdown; empty for a timeline entry
    author_type: str | None = None  # `user` or `agent` (as the message or proposal says)
    automation_paused: str | None = None  # an automation's: why it is paused now
    account_awaiting: bool | None = None  # an account's: whether it still awaits approval
    calendar_event: EventEntry | None = None  # a calendar event's (plan M10 task 4)
    calendar_subscription: SubscriptionEntry | None = None  # paused (plan M10 task 8b)
    calendar_account: AccountEntry | None = None  # a linked calendar's (plan M10 task 13c)
    event_proposal: ProposalEntry | None = None  # an agent's proposal (plan M10 task 19)
    drive_account: DriveEntry | None = None  # a Drive connection's (plan M11 task 3)
    mailbox: MailEntry | None = None  # a mailbox's (plan M11 task 15a)
    # An automation's, set by the service: paused as its agent lost the space it watches.
    agent_lost_space: bool = False
    page: PageEntry | None = None  # a watched page's


class ActivityRepository:
    def __init__(
        self,
        session: AsyncSession,
        scope: ConversationScope,
        skills: SkillProposalSight,
        automations: AutomationSight,
        *,
        manages_users: bool = False,
        member_spaces: Select[uuid.UUID] | None = None,
        moderated_spaces: Select[uuid.UUID] | None = None,
        drive_spaces: Select[uuid.UUID] | None = None,
        mail_spaces: Select[uuid.UUID] | None = None,
    ) -> None:
        self.session = session
        self.scope = scope
        self.viewer = Viewer(
            scope,
            skills,
            automations,
            manages_users,
            member_spaces,
            moderated_spaces,
            drive_spaces,
            mail_spaces,
        )

    def _mine(self) -> ColumnElement[bool]:
        return mine(self.viewer)

    async def page(
        self, before: uuid.UUID | None, limit: int, *, only_open: bool
    ) -> list[ActivityEntry]:
        """The person's notifications, newest first. A timeline entry (an assignment)
        has no author: its actor stands in, and it has no snippet (its body is a key
        and ids, which the client words). One bound to a proposal names the proposal's
        author and has no snippet either."""
        system = Message.kind == MessageKind.SYSTEM
        actor = cast(cast(Message.body_md, JSONB)["actor"].astext, Uuid)
        unbound = Notification.message_id.is_(None)
        about_skill = Notification.skill_proposal_id.is_not(None)
        about_automation = Notification.automation_id.is_not(None)
        about_account = Notification.account_id.is_not(None)
        about_event_proposal = Notification.event_proposal_id.is_not(None)
        about_page = Notification.page_id.is_not(None)
        author_id = case(
            (about_page, activity_pages.PAGE.updated_by_id),
            (about_event_proposal, activity_proposals.PROPOSAL.c.agent_id),
            (about_account, Notification.account_id),
            (about_automation, AUTOMATION.c.agent_id),
            (about_skill, SKILL_PROPOSAL.c.author_id),
            (unbound, PROPOSAL.c.author_id),
            (system, actor),
            else_=Message.author_id,
        )
        author_type = case(
            (about_page, activity_pages.PAGE.updated_by_type),
            (about_event_proposal, literal("agent", String)),
            (about_account, literal("user", String)),
            (about_automation, literal("agent", String)),
            (about_skill, SKILL_PROPOSAL.c.author_type),
            (unbound, PROPOSAL.c.author_type),
            (system, literal(None, String)),
            else_=Message.author_type,
        )
        snippet = case(
            (or_(unbound, system), literal("")),
            else_=func.left(Message.body_md, LOADED_CHARS),
        )
        stmt = (
            select(
                Notification,
                Conversation.kind,
                Conversation.name,
                Conversation.space_id,
                Conversation.page_id,
                ticket_hooks().number(Conversation.work_item_id),
                Message.parent_id,
                author_id,
                User.name,
                snippet,
                author_type,
                AUTOMATION.c.paused_reason,
                case((about_account, User.awaiting_approval_since.is_not(None)), else_=None),
                *activity_calendar.columns(self.scope.principal.id),
                *activity_subscriptions.columns(),
                *activity_sync.columns(),
                *activity_proposals.columns(),
                *activity_drive.columns(),
                *activity_mail.columns(),
                *activity_pages.columns(),
            )
            .outerjoin(Conversation, Conversation.id == Notification.conversation_id)
            .outerjoin(Message, Message.id == Notification.message_id)
            .outerjoin(PROPOSAL, PROPOSAL.c.id == Notification.proposal_id)
            .outerjoin(SKILL_PROPOSAL, SKILL_PROPOSAL.c.id == Notification.skill_proposal_id)
            .outerjoin(AUTOMATION, AUTOMATION.c.id == Notification.automation_id)
            .outerjoin(
                activity_calendar.EVENT,
                activity_calendar.EVENT.c.id == Notification.calendar_event_id,
            )
            .outerjoin(
                activity_subscriptions.SUBSCRIPTION,
                activity_subscriptions.SUBSCRIPTION.c.id == Notification.calendar_subscription_id,
            )
            .outerjoin(
                activity_sync.ACCOUNT,
                activity_sync.ACCOUNT.c.id == Notification.calendar_account_id,
            )
            .outerjoin(
                activity_proposals.PROPOSAL,
                activity_proposals.PROPOSAL.c.id == Notification.event_proposal_id,
            )
            .outerjoin(
                activity_drive.ACCOUNT,
                activity_drive.ACCOUNT.c.id == Notification.drive_account_id,
            )
            .outerjoin(activity_mail.MAILBOX, activity_mail.MAILBOX.c.id == Notification.mailbox_id)
            .outerjoin(activity_pages.PAGE, activity_pages.PAGE.id == Notification.page_id)
            .outerjoin(
                activity_pages.SPACE, activity_pages.SPACE.id == activity_pages.PAGE.space_id
            )
            .outerjoin(User, and_(User.id == author_id, User.org_id == Notification.org_id))
            .where(self._mine())
            .order_by(Notification.id.desc())
            .limit(limit)
        )
        if only_open:
            stmt = stmt.where(Notification.done_at.is_(None))
        if before is not None:
            stmt = stmt.where(Notification.id < before)
        return [
            replace(
                ActivityEntry(*row[:13]),
                snippet=start_of(row[9]),
                calendar_event=activity_calendar.entry(row[13:22]),
                calendar_subscription=activity_subscriptions.entry(row[22:27]),
                calendar_account=activity_sync.entry(row[27:34]),
                event_proposal=activity_proposals.entry(row[34:39]),
                drive_account=activity_drive.entry(row[39:43]),
                mailbox=activity_mail.entry(row[43:49]),
                page=activity_pages.entry(row[49:]),
            )
            for row in await self.session.execute(stmt)
        ]

    async def counts(self) -> tuple[int, int]:
        """(open, unread): not done; not done and not read."""
        open_ = Notification.done_at.is_(None)
        stmt = select(
            func.count().filter(open_),
            func.count().filter(open_, Notification.read_at.is_(None)),
        ).where(self._mine())
        row = (await self.session.execute(stmt)).one()
        return int(row[0]), int(row[1])

    async def mark(self, notification_id: uuid.UUID | None, *, done: bool) -> int:
        """Mark one notification (or, with None, every unread one) read, or done (and
        read); how many changed (a repeat changes nothing)."""
        stmt = update(Notification).where(self._mine())
        if notification_id is not None:
            stmt = stmt.where(Notification.id == notification_id)
        if done:
            stmt = stmt.where(Notification.done_at.is_(None)).values(
                done_at=func.now(), read_at=func.coalesce(Notification.read_at, func.now())
            )
        else:
            stmt = stmt.where(Notification.read_at.is_(None)).values(read_at=func.now())
        changed = await self.session.execute(stmt.returning(Notification.id))
        return len(changed.all())

    async def exists(self, notification_id: uuid.UUID) -> bool:
        stmt = select(Notification.id).where(self._mine(), Notification.id == notification_id)
        return await self.session.scalar(stmt) is not None
