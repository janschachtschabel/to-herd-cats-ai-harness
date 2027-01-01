"""Who sees a notification in the activity view: the one SQL condition the list, the
counters and the marking routes share (`ActivityRepository`; the module docstring of
`activity_repository.py` says what each kind of notification needs). Split from the
repository by responsibility (review M10 task 8b, R8b-8)."""

import uuid
from dataclasses import dataclass

from sqlalchemy import (
    ColumnElement,
    Select,
    String,
    Uuid,
    and_,
    column,
    exists,
    false,
    or_,
    select,
    table,
    true,
)
from sqlalchemy.orm import aliased

from app.modules.automations.sight import AutomationSight
from app.modules.automations.sight import seen as automation_seen
from app.modules.messaging import (
    activity_calendar,
    activity_drive,
    activity_mail,
    activity_pages,
    activity_proposals,
    activity_subscriptions,
    activity_sync,
)
from app.modules.messaging.models import Conversation, Message
from app.modules.messaging.notification_models import Notification, NotificationReason
from app.modules.messaging.repository import ConversationScope, visible_conversations
from app.modules.skills.sight import SkillProposalSight
from app.modules.skills.sight import seen as skill_proposal_seen

KNOWN = [reason.value for reason in NotificationReason]

# The proposals a notification may name (`proposals` builds on messaging, so it is not
# imported): who made one, for the activity's author.
PROPOSAL = table(
    "page_proposal",
    column("id", Uuid),
    column("author_type", String),
    column("author_id", Uuid),
)
# The same for skill proposals (`skills` builds on messaging), with their space.
SKILL_PROPOSAL = table(
    "skill_proposal",
    column("id", Uuid),
    column("space_id", Uuid),
    column("author_type", String),
    column("author_id", Uuid),
)

# The same for automations (`automations` builds on messaging): its agent is the
# entry's author, its pause reason (null once it runs again) what the client words.
AUTOMATION = table(
    "automation",
    column("id", Uuid),
    column("agent_id", Uuid),
    column("paused_reason", String),
    column("owner_user_id", Uuid),
    column("conversation_id", Uuid),
    column("state", String),
)
# Its agent's responsible person, for who may see it (`automations/sight.py`).
AGENT = table("agent", column("id", Uuid), column("responsible_user_id", Uuid))


@dataclass(frozen=True, slots=True)
class Viewer:
    """The person whose activity it is, with what decides her sight."""

    scope: ConversationScope
    skills: SkillProposalSight
    automations: AutomationSight
    manages_users: bool = False
    member_spaces: Select[uuid.UUID] | None = None  # a reminder's event, a watched page
    moderated_spaces: Select[uuid.UUID] | None = None  # a paused subscription's: she moderates
    drive_spaces: Select[uuid.UUID] | None = None  # a Drive connection's: she moderates
    mail_spaces: Select[uuid.UUID] | None = None  # a mailbox's: she moderates (task 15a)


def mine(viewer: Viewer) -> ColumnElement[bool]:
    """Her own notifications that she may see now, of reasons this release knows."""
    # Self-contained subqueries: the list joins `conversation` and `message` too.
    seen = select(Conversation.id).where(visible_conversations(viewer.scope)).correlate(None)
    kept = aliased(Message)
    live = (
        select(kept.id)
        .where(kept.id == Notification.message_id, kept.deleted_at.is_(None))
        .correlate_except(kept)
    )
    bound = and_(Notification.conversation_id.in_(seen), live.exists())
    about_proposal = and_(
        Notification.proposal_id.is_not(None),
        Notification.space_id.in_(viewer.scope.edit_space_ids.correlate(None)),
    )
    skill = SKILL_PROPOSAL.alias("seen_skill_proposal")
    sees_skill = (
        exists()
        .where(
            skill.c.id == Notification.skill_proposal_id,
            skill_proposal_seen(
                viewer.skills, skill.c.space_id, skill.c.author_type, skill.c.author_id
            ),
        )
        .correlate_except(skill)
    )
    about_skill = and_(Notification.skill_proposal_id.is_not(None), sees_skill)
    automation, agent = AUTOMATION.alias("seen_automation"), AGENT.alias("seen_agent")
    place = aliased(Conversation)
    sees_automation: ColumnElement[bool] = false()  # sees none: no sub-select at all
    if viewer.automations.sees:
        sees_automation = (
            exists()
            .where(
                automation.c.id == Notification.automation_id,
                automation.c.state != "deleted",  # deleted through the API: gone
                agent.c.id == automation.c.agent_id,
                place.id == automation.c.conversation_id,
                automation_seen(
                    viewer.automations,
                    automation.c.owner_user_id,
                    agent.c.responsible_user_id,
                    place.space_id,
                ),
            )
            .correlate_except(automation, agent, place)
        )
    about_automation = and_(Notification.automation_id.is_not(None), sees_automation)
    # My own second factor was locked (review M9b F9), or I own the installation and its
    # backups no longer reach Google Drive.
    own_lock = and_(
        Notification.reason.in_((NotificationReason.TOTP_LOCKED, NotificationReason.BACKUP_DRIVE)),
        Notification.account_id == viewer.scope.principal.id,
    )
    about_account = and_(
        Notification.account_id.is_not(None),
        or_(true() if viewer.manages_users else false(), own_lock),
    )
    about_event = activity_calendar.seen(viewer.scope.principal.id, viewer.member_spaces)
    about_subscription = activity_subscriptions.seen(viewer.moderated_spaces)
    about_sync = activity_sync.seen(viewer.scope.principal.id)
    about_proposal_event = activity_proposals.seen(viewer.scope.principal.id)
    about_drive = activity_drive.seen(viewer.scope.principal.id, viewer.drive_spaces)
    about_page = activity_pages.seen(viewer.member_spaces)
    about_mailbox = activity_mail.seen(viewer.scope.principal.id, viewer.mail_spaces)
    return and_(
        Notification.org_id == viewer.scope.org_id,
        Notification.user_id == viewer.scope.principal.id,
        Notification.reason.in_(KNOWN),
        or_(
            bound,
            about_proposal,
            about_skill,
            about_automation,
            about_account,
            about_event,
            about_subscription,
            about_sync,
            about_proposal_event,
            about_drive,
            about_mailbox,
            about_page,
        ),
    )
