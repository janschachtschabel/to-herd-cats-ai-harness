"""Who reaches the connectors of a purpose other than `mcp` (plan M10 decision 18, M11
decisions 3 to 6); `purposes.py` makes them, `oauth/flow.py` connects and disconnects
them.

- A person's own: `rule.use` (`calendar.sync`, `drive.connect`, `mail.connect`).
- A space's (`drive`, `mail`): to make or connect one, `rule.use` and `rule.space_use`
  (`drive.moderate`, `mail.moderate`) in the space as it is now; to disconnect one,
  `rule.space_use` alone (review M11 R1-4): a moderator lets a space's access go while
  the organisation's switch is off, as decision 5 lets existing ones rest.
- The organisation's (`backup` alone): `backup.manage`, to connect and to disconnect.
- By id (`space_connector`): a connector of a space the person cannot read answers like
  an unknown id, judged before any right (review M11 R1-2), so no refusal tells a real
  id from an unknown one."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can, require
from app.core.errors import Forbidden, NotFound
from app.core.principal import PrincipalType
from app.modules.ai.access import require_ai
from app.modules.connectors.models import Purpose
from app.modules.connectors.repository import (
    ConnectorRepository,
    personal_of,
    shared_of,
    space_of,
    standing_of,
)
from app.modules.connectors.rules import rule_for


async def require_right(
    session: AsyncSession, actor: Actor, purpose: Purpose, action: Action
) -> None:
    """`mcp`: hidden without the right (404 `ai.not_found`); every other purpose: 403."""
    if purpose == Purpose.MCP:
        await require_ai(session, actor, action)
    else:
        await require(session, actor, action)


async def require_use(session: AsyncSession, actor: Actor, purpose: Purpose) -> None:
    """A person (agents never hold a connector) with the purpose's `rule.use`."""
    _person_only(actor)
    await require_right(session, actor, purpose, rule_for(purpose).use)


def not_mcp(purpose: Purpose) -> None:
    """An MCP connector is made and reached through `ConnectorService` (its names and
    `ai.use`'s 404); asking this module for one is a programming error."""
    if purpose == Purpose.MCP:
        raise ValueError("purposes serves people's and spaces' connectors, not mcp ones")


async def personal_repository(
    session: AsyncSession, actor: Actor, purpose: Purpose
) -> ConnectorRepository:
    """The acting person's own connectors of `purpose` (never `mcp`), after checking
    `rule.use`."""
    not_mcp(purpose)
    await require_use(session, actor, purpose)
    return personal_of(session, actor.org_id, actor.principal.id, purpose)


async def shared_repository(
    session: AsyncSession, actor: Actor, purpose: Purpose
) -> ConnectorRepository:
    """The organisation's one kind of connector that is neither `mcp` nor somebody's: the
    backups' (`Purpose.BACKUP`), after checking `rule.use` (`backup.manage`)."""
    if purpose != Purpose.BACKUP:
        raise ValueError("only the backups' connector belongs to the organisation")
    await require_use(session, actor, purpose)
    return shared_of(session, actor.org_id, purpose)


async def space_repository(
    session: AsyncSession,
    actor: Actor,
    purpose: Purpose,
    space_id: uuid.UUID,
    *,
    connecting: bool = True,
) -> ConnectorRepository:
    """The space's connectors of `purpose` (`drive`, `mail`), after checking the acting
    person's `rule.space_use` in the space as it is now (a space she may not read: 404
    `space.not_found`; the right missing: 403; an admin without a membership: audited,
    `access.require`) and, when `connecting` (making or connecting one), `rule.use`."""
    rule = rule_for(purpose)
    if rule.space_use is None:
        raise ValueError("no space owns a connector of this purpose")
    if connecting:
        await require_use(session, actor, purpose)
    else:
        _person_only(actor)
    await require(session, actor, rule.space_use, space_id)
    return space_of(session, actor.org_id, space_id, purpose)


async def space_connector(
    session: AsyncSession,
    actor: Actor,
    connector_id: uuid.UUID,
    purpose: Purpose,
    *,
    connecting: bool = True,
) -> ConnectorRepository:
    """The repository of a space's connector of `purpose`, named by id: 404
    `connector.not_found` for no such connector and for one of a space the person cannot
    read, before any right is judged; then `space_repository`'s checks."""
    found = await standing_of(session, actor.org_id, connector_id)
    unknown = NotFound(code="connector.not_found")
    if found is None or found.space_id is None or found.purpose != purpose:
        raise unknown
    if not await can(session, actor, Action.SPACE_READ, found.space_id):
        raise unknown
    try:
        return await space_repository(
            session, actor, purpose, found.space_id, connecting=connecting
        )
    except NotFound:
        raise unknown from None


def _person_only(actor: Actor) -> None:
    if actor.principal.type != PrincipalType.USER:
        raise Forbidden(code="auth.permission_denied")
