"""Spaces as the API shows them to one person: with their role there and the team."""

from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import my_roles
from app.core.actor import Actor
from app.modules.spaces.models import Space
from app.modules.spaces.schemas import SpaceOut, TeamRef
from app.modules.spaces.teams import SpaceTeams
from app.modules.wiki_care.repository import CareRepository


async def spaces_out(
    session: AsyncSession, actor: Actor, spaces: Sequence[Space]
) -> list[SpaceOut]:
    roles = await my_roles(session, actor, [s.id for s in spaces])
    teams = await SpaceTeams(session).of(actor.org_id, spaces)
    refs = {team_id: TeamRef(id=team.id, name=team.name) for team_id, team in teams.items()}
    kept = await CareRepository(session, actor.org_id).kept([s.id for s in spaces])
    return [
        SpaceOut.of(
            s,
            roles.get(s.id),
            refs.get(s.team_id) if s.team_id else None,
            kept_by_ai=s.id in kept,
        )
        for s in spaces
    ]


async def space_out(session: AsyncSession, actor: Actor, space: Space) -> SpaceOut:
    return (await spaces_out(session, actor, [space]))[0]
