"""The one permission check (spec 4.2). Every service asks `require` (or `can`); there
is no other place that decides who may do what.

- System admins and owners may do everything, in every space of their organisation,
  except what only an owner may (`OWNER_ONLY_ACTIONS`: `backup.manage`).
- System-wide actions follow the system role (`SYSTEM_ROLE_ACTIONS`), except the
  derived ones (`DERIVED_ACTIONS`): `ai.use` holds whoever the AI assignment gives a
  usable connection (`modules/ai/effective.py`), `agent.create_personal` whoever has
  `ai.use` while the organisation allows personal agents, `mcp.use` every active
  person but guests while the organisation's MCP switch is on
  (`modules/tokens/standing.py`), `calendar.sync` and `calendar.feed` likewise with
  the calendar sync and feeds switches (`modules/calendars/standing.py`), and
  `drive.connect` and `mail.connect` with the Drive and mail switches
  (`modules/integrations/standing.py`); no role grants any of them.
- Inside a space the effective role decides: the highest of the actor's direct role
  and its groups' roles; in `open` spaces everyone but a guest is at least `viewer`.
- A space the actor may not read does not exist for it: `require` answers 404 as for
  an unknown id, and 403 only where the space is visible but the right is missing.
- An actor with a `read_scope` (an agent's run, spec 5.6) sees only the spaces it
  lists, and holds at most the role it gives there, admins included. One with a
  `write_scope` (plan M6 decision 5) writes only in the spaces it lists (`viewer`
  elsewhere, and no channel posts there), admins included. A read scope without
  `drafts` shows pages as to a viewer: drafts are seen (`draft_space_ids`,
  `sees_drafts`) with `page.edit` and only by actors without such a scope.
- When an admin gets into a team or personal space only through admin power (no
  membership of their own or through a group), `require` notes it in the audit log
  (spec 5.5), at most once per admin, space and UTC day. `can` only answers.

Each check is one SQL query (`AccessRepository.facts`); lists filter with the SQL of
`visible_space_ids`, which the check itself uses for readability. Lists that must not
grow with admin power (calendars, plan M10 decision 3) filter with `member_space_ids`.
"""

import uuid
from collections.abc import Sequence

from sqlalchemy import Select, false
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access_repository import (
    AccessFacts,
    AccessRepository,
    first_time,
    ids_with_role_stmt,
    member_ids_stmt,
    visible_ids_stmt,
)
from app.core.actor import Actor
from app.core.errors import Forbidden, NotFound, Unauthorized
from app.core.permissions import (
    ADMIN_ROLES,
    DERIVED_ACTIONS,
    OPEN_SPACE_FLOOR,
    OPEN_SPACE_READERS,
    SPACE_ACTION_MIN_ROLE,
    SYSTEM_ROLE_ACTIONS,
    WRITE_ACTIONS,
    Action,
    SpaceRole,
)
from app.core.principal import PrincipalType
from app.modules.ai.effective import effective_assignment, personal_agents_allowed
from app.modules.audit.models import ADMIN_ACCESS
from app.modules.audit.recorder import record_admin_access
from app.modules.auth.context import AuthContext
from app.modules.boards.standing import holds_board_use
from app.modules.calendars.standing import holds_calendar_feed, holds_calendar_sync
from app.modules.groups.repository import GroupRepository
from app.modules.integrations.standing import Switch, holds_connect
from app.modules.spaces.models import SpaceKind
from app.modules.tokens.standing import holds_mcp_use

# The derived connect rights and the organisation's switch each follows (plan M11).
_CONNECT_SWITCHES = {
    Action.DRIVE_CONNECT: Switch.DRIVE,
    Action.MAIL_CONNECT: Switch.MAIL,
    Action.OBSIDIAN_CONNECT: Switch.OBSIDIAN,
}

# Spaces an admin may open without a membership, but not unnoticed.
ADMIN_ACCESS_AUDITED_KINDS = frozenset({SpaceKind.TEAM, SpaceKind.PERSONAL})

__all__ = [
    "Action",
    "Actor",
    "actor_for",
    "can",
    "draft_space_ids",
    "held_by_admin_power",
    "member_space_ids",
    "my_roles",
    "require",
    "sees_drafts",
    "space_ids_with",
    "space_role",
    "system_permissions",
    "visible_space_ids",
]


async def actor_for(session: AsyncSession, auth: AuthContext) -> Actor:
    """The caller as the check sees them. A deactivated person does not act."""
    if not auth.user.is_active:
        raise Unauthorized(code="auth.session_invalid")
    group_ids = await GroupRepository(session).group_ids_for(auth.principal)
    return Actor(auth.org_id, auth.principal, auth.system_role, group_ids)


def visible_space_ids(actor: Actor) -> Select[uuid.UUID]:
    """The ids of every space `actor` may read, as SQL for list filters."""
    return visible_ids_stmt(actor)


def member_space_ids(actor: Actor) -> Select[uuid.UUID]:
    """The ids of every space `actor` belongs to, as SQL for list filters that hold
    for admins as for anyone (calendars, plan M10 decision 3): its memberships (own or
    through a group) and the open spaces its role reads, never what admin power opens.
    An admin reaches another space by naming it (`require`, audited)."""
    return member_ids_stmt(actor)


def space_ids_with(actor: Actor, action: Action) -> Select[uuid.UUID]:
    """The ids of every space where `actor` may do the space action, as SQL for list
    filters (`can` for each space, in one statement)."""
    return ids_with_role_stmt(actor, SPACE_ACTION_MIN_ROLE[action])


def draft_space_ids(actor: Actor) -> Select[uuid.UUID]:
    """The ids of every space where `actor` sees drafts, as SQL for list filters:
    where it holds `page.edit`, unless its read scope keeps it to published pages."""
    stmt = space_ids_with(actor, Action.PAGE_EDIT)
    return stmt if actor.sees_drafts else stmt.where(false())


async def sees_drafts(session: AsyncSession, actor: Actor, space_id: uuid.UUID) -> bool:
    """`draft_space_ids` for one space."""
    return actor.sees_drafts and await can(session, actor, Action.PAGE_EDIT, space_id)


async def space_role(session: AsyncSession, actor: Actor, space_id: uuid.UUID) -> SpaceRole | None:
    """The actor's effective role in the space; None without one (admins included)."""
    return _effective_role(await AccessRepository(session).facts(actor, space_id))


async def system_permissions(session: AsyncSession, actor: Actor) -> list[Action]:
    """The system-wide actions the actor holds now, sorted; none once it no longer acts.
    Space-scoped actions are not listed: they depend on the space (see `my_roles`)."""
    role = (await AccessRepository(session).facts(actor, None)).system_role
    if role is None:
        return []
    held = [a for a in SYSTEM_ROLE_ACTIONS[role] if a not in SPACE_ACTION_MIN_ROLE]
    held += [a for a in sorted(DERIVED_ACTIONS) if await _derived(session, actor, a)]
    return sorted(held, key=lambda a: a.value)


async def my_roles(
    session: AsyncSession, actor: Actor, space_ids: Sequence[uuid.UUID]
) -> dict[uuid.UUID, SpaceRole | None]:
    """The role to show the actor for each space, in one query: the effective role, and
    `admin` for system admins and owners, who hold every right in every space (E4).
    For display only; decisions go through `can` and `require`."""
    if not space_ids:
        return {}
    facts = await AccessRepository(session).facts_in(actor, space_ids)
    return {space_id: _shown_role(facts[space_id]) for space_id in space_ids if space_id in facts}


async def can(
    session: AsyncSession, actor: Actor, action: Action, space_id: uuid.UUID | None = None
) -> bool:
    if action in DERIVED_ACTIONS:
        return await _derived(session, actor, action)
    if action in SPACE_ACTION_MIN_ROLE and space_id is None:
        return False
    scoped = space_id if action in SPACE_ACTION_MIN_ROLE else None
    return _allows(await AccessRepository(session).facts(actor, scoped), action)


async def require(
    session: AsyncSession, actor: Actor, action: Action, space_id: uuid.UUID | None = None
) -> None:
    """Raise unless the actor may do `action` (in the space, if given)."""
    if action in DERIVED_ACTIONS:
        if not await _derived(session, actor, action):
            raise Forbidden(code="auth.permission_denied")
        return
    facts = await AccessRepository(session).facts(actor, space_id)
    if space_id is not None and not facts.readable:
        raise NotFound(code="space.not_found")
    if not _allows(facts, action):
        raise Forbidden(code="auth.permission_denied")
    if space_id is not None and facts.kind is not None and _by_admin_power(facts):
        if first_time(session, (ADMIN_ACCESS, actor.principal, space_id)):
            await record_admin_access(session, actor, space_id, facts.kind)


async def held_by_admin_power(
    session: AsyncSession, actor: Actor, action: Action, space_id: uuid.UUID
) -> bool:
    """Whether the actor may do the space action in the space only through its admin
    role: it may, and its membership (own, through a group, or an open space its role
    reads) would not let it. For audits of writes by admin power (plan M10 task 3b)."""
    if actor.system_role not in ADMIN_ROLES:
        return False
    facts = await AccessRepository(session).facts(actor, space_id)
    if not _allows(facts, action):
        return False
    role = _effective_role(facts)
    return role is None or role < SPACE_ACTION_MIN_ROLE[action]


async def _derived(session: AsyncSession, actor: Actor, action: Action) -> bool:
    """`ai.use`: a person whose assignment gives a usable connection (active, no
    guest: `effective.judge` reads both afresh). `agent.create_personal`: `ai.use`
    while the organisation allows personal agents. `mcp.use`: the person as now and
    the organisation's switch (no AI assignment needed). `calendar.sync` and
    `calendar.feed`: the same, with the organisation's calendar sync and feeds
    switches; `drive.connect` and `mail.connect` with the Drive and mail switches;
    `board.use` with the whiteboard switch, guests too."""
    if actor.principal.type != PrincipalType.USER:
        return False
    if action == Action.MCP_USE:
        return await holds_mcp_use(session, actor.org_id, actor.principal.id)
    if action == Action.CALENDAR_SYNC:
        return await holds_calendar_sync(session, actor.org_id, actor.principal.id)
    if action == Action.CALENDAR_FEED:
        return await holds_calendar_feed(session, actor.org_id, actor.principal.id)
    if action == Action.BOARD_USE:
        return await holds_board_use(session, actor.org_id, actor.principal.id)
    if action in _CONNECT_SWITCHES:
        switch = _CONNECT_SWITCHES[action]
        return await holds_connect(session, actor.org_id, actor.principal.id, switch)
    if await effective_assignment(session, actor.org_id, actor.principal.id) is None:
        return False
    if action == Action.AGENT_CREATE_PERSONAL:
        return await personal_agents_allowed(session, actor.org_id)
    assert action == Action.AI_USE
    return True


def _by_admin_power(facts: AccessFacts) -> bool:
    return (
        facts.system_role in ADMIN_ROLES
        and facts.kind in ADMIN_ACCESS_AUDITED_KINDS
        and facts.member_role is None
    )


def _shown_role(facts: AccessFacts) -> SpaceRole | None:
    if facts.system_role in ADMIN_ROLES:
        return _capped(SpaceRole.ADMIN, facts)
    return _effective_role(facts)


def _effective_role(facts: AccessFacts) -> SpaceRole | None:
    if facts.system_role is None or facts.kind is None:
        return None
    opens = facts.kind == SpaceKind.OPEN and facts.system_role in OPEN_SPACE_READERS
    roles = [r for r in (facts.member_role, OPEN_SPACE_FLOOR if opens else None) if r]
    return _capped(max(roles, default=None), facts)


def _capped(role: SpaceRole | None, facts: AccessFacts) -> SpaceRole | None:
    if role is None:
        return role
    if facts.cap is not None:
        role = min(role, facts.cap)
    return role if facts.writable else min(role, SpaceRole.VIEWER)


def _allows(facts: AccessFacts, action: Action) -> bool:
    if facts.system_role is None:
        return False
    if action not in SPACE_ACTION_MIN_ROLE:
        return action in SYSTEM_ROLE_ACTIONS[facts.system_role]
    if not facts.readable or (action in WRITE_ACTIONS and not facts.writable):
        return False
    if facts.system_role in ADMIN_ROLES:
        role: SpaceRole | None = _capped(SpaceRole.ADMIN, facts)
    else:
        role = _effective_role(facts)
    return role is not None and role >= SPACE_ACTION_MIN_ROLE[action]
