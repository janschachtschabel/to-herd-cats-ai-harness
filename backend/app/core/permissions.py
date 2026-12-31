"""The permission catalogue (spec 5.3) and which roles grant what. Values arrive with
the milestone that needs them. The rules are applied in one place: `app.core.access`."""

from enum import StrEnum

from app.core.principal import SystemRole


class Action(StrEnum):
    # Space-scoped
    SPACE_READ = "space.read"
    SPACE_MANAGE = "space.manage"
    PAGE_CREATE = "page.create"
    PAGE_EDIT = "page.edit"  # also: see drafts; publish one's own drafts
    PAGE_PUBLISH = "page.publish"  # publish anyone's drafts
    PAGE_TRASH = "page.trash"  # put into and take out of the trash
    PAGE_MODERATE = "page.moderate"  # also: the space's tags
    CHANNEL_POST = "channel.post"  # write and react in the space's channels and threads
    CHANNEL_MANAGE = "channel.manage"  # create, rename, archive channels; delete others' posts
    TICKET_READ = "ticket.read"  # see the space's tickets, their threads and statuses
    TICKET_CREATE = "ticket.create"
    TICKET_EDIT = "ticket.edit"  # also: assign oneself an unassigned ticket, or let go of it
    TICKET_ASSIGN = "ticket.assign"  # assign anyone who may read tickets in the space
    BOARD_READ = "board.read"  # see the space's whiteboards
    BOARD_EDIT = "board.edit"  # make boards, change what lies on them
    BOARD_MODERATE = "board.moderate"  # lock a board for AI; delete another person's
    CALENDAR_READ = "calendar.read"  # see the space's calendars and their events (plan M10)
    CALENDAR_WRITE = "calendar.write"  # create, change and delete events in them
    CALENDAR_MODERATE = "calendar.moderate"  # create, rename, archive calendars; import
    # Google Drive and mail (plan M11 decision 4): what a space's own connection gives.
    DRIVE_READ = "drive.read"  # details and content through the space's Drive connection
    DRIVE_MODERATE = "drive.moderate"  # connect the space; attach through it; lock links
    MAIL_READ = "mail.read"  # read the space's team mailbox, take mail over
    MAIL_SEND = "mail.send"  # drafts and sending from the team mailbox
    MAIL_MODERATE = "mail.moderate"  # connect the team mailbox, switch its intake
    # System-wide
    SPACE_CREATE = "space.create"
    DIRECTORY_READ = "directory.read"  # find people and groups to add to a space
    USER_MANAGE = "user.manage"
    GROUP_MANAGE = "group.manage"
    AUDIT_READ = "audit.read"
    PAGE_PURGE = "page.purge"  # delete a trashed page for good (system admins)
    TAG_MANAGE = "tag.manage"  # system-wide tags (space tags: `page.moderate`)
    DM_INSPECT = "dm.inspect"  # read others' direct messages: audited, with a reason, 60 min
    AI_MANAGE = "ai.manage"  # AI connections, assignments and usage (spec 7)
    AGENT_MANAGE = "agent.manage"  # create and change the organisation's agents (spec 8.1)
    SKILL_MANAGE = "skill.manage"  # organisation-wide skills (space skills: `page.moderate`)
    # Backups and restores (plan M9 decision 10): owners only, never admins. An archive
    # holds direct messages that admins read only through the audited inspection.
    BACKUP_MANAGE = "backup.manage"
    CALENDAR_MANAGE = "calendar.manage"  # the organisation's calendar switches (plan M10)
    # The organisation's Drive and mail switches, Google apps, overview and disconnecting
    # (plan M11 decisions 3 to 5): admins; never anyone's content.
    DRIVE_MANAGE = "drive.manage"
    MAIL_MANAGE = "mail.manage"
    BOARD_MANAGE = "board.manage"  # the organisation's whiteboard switch: admins
    OBSIDIAN_MANAGE = "obsidian.manage"  # the organisation's Obsidian switch: admins
    AI_USE = "ai.use"  # derived from the AI assignment, never from a role (DERIVED_ACTIONS)
    # Own personal agents (spec 8.1, plan M6 decision 13): derived, `ai.use` while the
    # organisation allows personal agents.
    AGENT_CREATE_PERSONAL = "agent.create_personal"
    # Access tokens for `/mcp` (plan M8 decision 5): derived, every active person but
    # guests while the organisation's switch is on.
    MCP_USE = "mcp.use"
    # Connecting one's own external calendars (plan M10 decision 2): derived, every
    # active person but guests while the organisation's sync switch is on.
    CALENDAR_SYNC = "calendar.sync"
    # One's own outgoing iCalendar feeds (plan M10 decision 11): derived likewise, with
    # the organisation's feeds switch.
    CALENDAR_FEED = "calendar.feed"
    # Connecting one's own Google Drive or mailbox (plan M11 decision 4): derived, every
    # active person but guests while the organisation's switch for it is on.
    DRIVE_CONNECT = "drive.connect"
    MAIL_CONNECT = "mail.connect"
    BOARD_USE = "board.use"  # derived: everyone while the whiteboard switch is on
    OBSIDIAN_CONNECT = "obsidian.connect"  # an Obsidian vault with a space, likewise


class SpaceRole(StrEnum):
    """A role inside one space, ordered `viewer < editor < moderator < admin` (by rank,
    not alphabetically, so `max()` gives the strongest)."""

    VIEWER = "viewer"
    EDITOR = "editor"
    MODERATOR = "moderator"
    ADMIN = "admin"

    @property
    def rank(self) -> int:
        return list(SpaceRole).index(self)

    @classmethod
    def from_rank(cls, rank: int) -> "SpaceRole":
        return list(cls)[rank]

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, SpaceRole):
            return NotImplemented
        return self.rank < other.rank

    def __le__(self, other: object) -> bool:
        if not isinstance(other, SpaceRole):
            return NotImplemented
        return self.rank <= other.rank

    def __gt__(self, other: object) -> bool:
        if not isinstance(other, SpaceRole):
            return NotImplemented
        return self.rank > other.rank

    def __ge__(self, other: object) -> bool:
        if not isinstance(other, SpaceRole):
            return NotImplemented
        return self.rank >= other.rank


# The lowest space role each space-scoped action needs.
SPACE_ACTION_MIN_ROLE: dict[Action, SpaceRole] = {
    Action.SPACE_READ: SpaceRole.VIEWER,
    Action.SPACE_MANAGE: SpaceRole.ADMIN,
    Action.PAGE_CREATE: SpaceRole.EDITOR,
    Action.PAGE_EDIT: SpaceRole.EDITOR,
    Action.PAGE_PUBLISH: SpaceRole.MODERATOR,
    Action.PAGE_TRASH: SpaceRole.MODERATOR,
    Action.PAGE_MODERATE: SpaceRole.MODERATOR,
    Action.CHANNEL_POST: SpaceRole.VIEWER,
    Action.CHANNEL_MANAGE: SpaceRole.MODERATOR,
    Action.TICKET_READ: SpaceRole.VIEWER,
    Action.TICKET_CREATE: SpaceRole.EDITOR,
    Action.TICKET_EDIT: SpaceRole.EDITOR,
    Action.TICKET_ASSIGN: SpaceRole.MODERATOR,
    Action.BOARD_READ: SpaceRole.VIEWER,
    Action.BOARD_EDIT: SpaceRole.EDITOR,
    Action.BOARD_MODERATE: SpaceRole.MODERATOR,
    Action.CALENDAR_READ: SpaceRole.VIEWER,
    Action.CALENDAR_WRITE: SpaceRole.EDITOR,
    Action.CALENDAR_MODERATE: SpaceRole.MODERATOR,
    Action.DRIVE_READ: SpaceRole.VIEWER,
    Action.DRIVE_MODERATE: SpaceRole.MODERATOR,
    # A team mailbox holds post from outside with people's data: authors, not readers
    # (in an open space everyone reads; decision 4).
    Action.MAIL_READ: SpaceRole.EDITOR,
    Action.MAIL_SEND: SpaceRole.EDITOR,
    Action.MAIL_MODERATE: SpaceRole.MODERATOR,
}

# The space actions that only read; every other space action writes (a `write_scope`
# holds them, `core/actor.WriteScope`).
READ_ACTIONS: frozenset[Action] = frozenset(
    {
        Action.SPACE_READ,
        Action.TICKET_READ,
        Action.BOARD_READ,
        Action.CALENDAR_READ,
        Action.DRIVE_READ,
        Action.MAIL_READ,
    }
)
WRITE_ACTIONS: frozenset[Action] = frozenset(SPACE_ACTION_MIN_ROLE) - READ_ACTIONS

# System roles that hold every right, in every space of their organisation (E4).
ADMIN_ROLES: frozenset[SystemRole] = frozenset({SystemRole.OWNER, SystemRole.ADMIN})

# System-wide actions no role grants: `access.can` derives them (`ai.use` from the
# person's AI assignment, plan M5 decision 5; `agent.create_personal` from `ai.use`
# and the organisation's switch, plan M6 decision 13; `mcp.use` from the
# organisation's MCP switch, plan M8 decision 5; `calendar.sync` from the
# organisation's calendar sync switch and `calendar.feed` from its feeds switch, plan
# M10 decision 2; `drive.connect` and `mail.connect` from the organisation's Drive and
# mail switches, plan M11 decision 4; `board.use` from the whiteboard switch).
DERIVED_ACTIONS: frozenset[Action] = frozenset(
    {
        Action.AI_USE,
        Action.AGENT_CREATE_PERSONAL,
        Action.MCP_USE,
        Action.CALENDAR_SYNC,
        Action.CALENDAR_FEED,
        Action.DRIVE_CONNECT,
        Action.MAIL_CONNECT,
        Action.OBSIDIAN_CONNECT,
        Action.BOARD_USE,
    }
)

# System-wide actions only the owner holds (an admin holds every other one).
OWNER_ONLY_ACTIONS: frozenset[Action] = frozenset({Action.BACKUP_MANAGE})

# System-wide actions per system role.
SYSTEM_ROLE_ACTIONS: dict[SystemRole, frozenset[Action]] = {
    SystemRole.OWNER: frozenset(Action) - DERIVED_ACTIONS,
    SystemRole.ADMIN: frozenset(Action) - DERIVED_ACTIONS - OWNER_ONLY_ACTIONS,
    SystemRole.MEMBER: frozenset({Action.SPACE_CREATE, Action.DIRECTORY_READ}),
    SystemRole.GUEST: frozenset(),
}

# System roles that read every `open` space as `viewer` without a membership; guests
# see only spaces they are members of.
OPEN_SPACE_READERS: frozenset[SystemRole] = frozenset(
    {SystemRole.OWNER, SystemRole.ADMIN, SystemRole.MEMBER}
)
OPEN_SPACE_FLOOR = SpaceRole.VIEWER
