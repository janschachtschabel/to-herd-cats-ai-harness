"""Imports every model, so `Base.metadata` is complete (alembic, schema checks)."""

from app.core.models_base import Base
from app.core.outbox import EventDelivery, EventOutbox
from app.core.ratelimit import RateLimitHit
from app.core.storage_tombstone_repository import StorageTombstone
from app.demo.models import DemoLoad
from app.modules.agents.approvals.models import Approval, RunQuestion
from app.modules.agents.ask_models import QuestionReads, RunAsk
from app.modules.agents.memory_models import AgentMemory
from app.modules.agents.models import Agent, AgentTool
from app.modules.agents.run_control_models import RateWindow, RunCancelRequest
from app.modules.agents.run_models import Run, RunEvent
from app.modules.ai.models import (
    AiBudget,
    AiConnection,
    GroupAssignment,
    OrgAssignment,
    UsageRecord,
    UserAssignment,
)
from app.modules.audit.models import AuditLog
from app.modules.auth.models import UserSession
from app.modules.automations.event_models import AutomationEvent
from app.modules.automations.models import Automation, AutomationFiring
from app.modules.backup_drive.models import BackupDrive
from app.modules.backups.models import BackupRun
from app.modules.boards.image_models import BoardImage
from app.modules.boards.item_models import BoardItem
from app.modules.boards.models import Board, BoardSetting
from app.modules.boards.vote_models import BoardVote
from app.modules.calendars.attendee_models import CalendarEventAttendee
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.feed_models import CalendarFeed
from app.modules.calendars.models import Calendar, CalendarSetting
from app.modules.calendars.proposal_models import CalendarEventProposal
from app.modules.calendars.reminder_models import CalendarEventReminder
from app.modules.calendars.subscription_models import CalendarSubscription
from app.modules.calendars.sync.conflict_models import CalendarSyncConflict
from app.modules.calendars.sync.models import CalendarAccount, CalendarEventLink, CalendarLink
from app.modules.calendars.sync.remote_deletion_models import CalendarRemoteDeletion
from app.modules.connectors.models import Connector
from app.modules.drive.link_models import DriveLink
from app.modules.drive.models import DriveAccount
from app.modules.favorites.models import Favorite
from app.modules.groups.models import Group, GroupMember
from app.modules.integrations.models import IntegrationSetting
from app.modules.mail.attempt_models import MailSendAttempt
from app.modules.mail.draft_models import MailDraft
from app.modules.mail.models import Mailbox
from app.modules.mail.ref_models import MailRef
from app.modules.maintenance.models import Maintenance
from app.modules.mcp_servers.models import McpServer, McpServerTool
from app.modules.mcp_tools.models import McpCall
from app.modules.messaging.inspection_models import DmInspection
from app.modules.messaging.models import (
    Conversation,
    ConversationParticipant,
    Message,
)
from app.modules.messaging.notification_models import Notification
from app.modules.messaging.social_models import ConversationRead, MessageMention, Reaction
from app.modules.oauth.models import OAuthClient, OAuthFlow
from app.modules.oidc.models import OidcFlow, OidcProvider, UserIdentity
from app.modules.orgs.models import Organization
from app.modules.page_watch.models import PageWatch
from app.modules.proposals.models import PageProposal
from app.modules.setup.models import InstallationSetup
from app.modules.skills.models import AgentSkill, Skill, SkillVersion
from app.modules.skills.proposal_models import SkillProposal
from app.modules.spaces.models import Space, SpaceMember
from app.modules.tags.models import Tag, Tagging
from app.modules.tickets.models import (
    Sprint,
    TicketCounter,
    TicketPageLink,
    TicketStatus,
    WorkItem,
)
from app.modules.tickets.place_models import TicketPlace
from app.modules.tokens.models import AccessToken, McpSetting
from app.modules.totp.models import SignInChallenge, TotpRecoveryCode, UserTotp
from app.modules.users.models import User
from app.modules.wiki.collab_models import (
    CollabGrant,
    CollabInstance,
    CollabPageOwner,
    PageCollabState,
)
from app.modules.wiki.conversion_models import AttachmentConversion
from app.modules.wiki.models import Attachment, Page, PageVersion

__all__ = [
    "AttachmentConversion",
    "BackupDrive",
    "BackupRun",
    "DemoLoad",
    "Maintenance",
    "StorageTombstone",
    "AccessToken",
    "McpSetting",
    "Agent",
    "AgentMemory",
    "AgentSkill",
    "Board",
    "BoardImage",
    "BoardItem",
    "BoardSetting",
    "BoardVote",
    "Calendar",
    "CalendarSetting",
    "CalendarEvent",
    "CalendarEventAttendee",
    "CalendarEventReminder",
    "CalendarFeed",
    "CalendarSubscription",
    "CalendarAccount",
    "CalendarEventLink",
    "CalendarLink",
    "CalendarSyncConflict",
    "CalendarRemoteDeletion",
    "CalendarEventProposal",
    "Favorite",
    "PageWatch",
    "IntegrationSetting",
    "MailDraft",
    "MailRef",
    "MailSendAttempt",
    "Mailbox",
    "AgentTool",
    "AiBudget",
    "AiConnection",
    "Approval",
    "GroupAssignment",
    "OrgAssignment",
    "UsageRecord",
    "UserAssignment",
    "RateWindow",
    "QuestionReads",
    "Run",
    "RunAsk",
    "RunCancelRequest",
    "RunEvent",
    "RunQuestion",
    "Attachment",
    "AuditLog",
    "Automation",
    "AutomationEvent",
    "AutomationFiring",
    "Base",
    "CollabGrant",
    "CollabInstance",
    "CollabPageOwner",
    "Connector",
    "Conversation",
    "ConversationRead",
    "ConversationParticipant",
    "DmInspection",
    "EventDelivery",
    "EventOutbox",
    "DriveAccount",
    "DriveLink",
    "Group",
    "GroupMember",
    "McpCall",
    "McpServer",
    "McpServerTool",
    "OAuthClient",
    "OAuthFlow",
    "OidcFlow",
    "OidcProvider",
    "Message",
    "MessageMention",
    "Notification",
    "Organization",
    "Page",
    "PageCollabState",
    "SkillProposal",
    "PageProposal",
    "InstallationSetup",
    "PageVersion",
    "RateLimitHit",
    "Reaction",
    "Space",
    "Skill",
    "SkillVersion",
    "SpaceMember",
    "Sprint",
    "Tag",
    "Tagging",
    "TicketCounter",
    "TicketPageLink",
    "TicketPlace",
    "TicketStatus",
    "User",
    "UserIdentity",
    "UserTotp",
    "TotpRecoveryCode",
    "SignInChallenge",
    "UserSession",
    "WorkItem",
]
