"""Which areas the AI chat can use for a person now, so that its start page promises
nothing else: those an administrator left on, and of these

- e-mail: only with a mailbox of her own that she opened to AI (`mail/agent_access.py`);
- Google Drive: only while it is on and some link is there that AI may know of;
- whiteboards: only while they are on;
- agents: only when there is one she may ask.

It names what to offer; every run and every tool checks again what holds."""

import uuid
from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, can
from app.modules.agents.repository import AgentRepository
from app.modules.ai.effective import personal_agents_allowed
from app.modules.ai.models import DataLocation
from app.modules.assistant.areas import Area, Mode
from app.modules.drive.link_repository import LinkRepository
from app.modules.mail import agent_access


async def reachable(
    session: AsyncSession, actor: Actor, location: DataLocation, modes: Mapping[Area, Mode | None]
) -> list[Area]:
    """In the order of `Area`; an area whose tools were set one by one counts as on."""
    on = [area for area in Area if modes[area] != Mode.OFF]
    return [area for area in on if await _there(session, actor, location, area)]


async def _there(session: AsyncSession, actor: Actor, location: DataLocation, area: Area) -> bool:
    me: uuid.UUID = actor.principal.id
    if area == Area.MAIL:
        mail = await agent_access.for_call(session, actor, location, own_person=me)
        return bool(await mail.mailboxes())
    if area == Area.DRIVE:
        links = LinkRepository(session, actor.org_id)
        return await can(session, actor, Action.DRIVE_CONNECT) and bool(
            await links.agents_see(actor, location, limit=1)
        )
    if area == Area.BOARDS:
        return await can(session, actor, Action.BOARD_USE)
    if area == Area.AGENTS:
        personal = await personal_agents_allowed(session, actor.org_id)
        agents = AgentRepository(session, actor.org_id)
        return bool(await agents.addressable(me, 1, personal=personal))
    return True
