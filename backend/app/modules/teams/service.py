"""Teams as people make and choose them (spec 2026-12-25-teams-design): a group kept as
a team, its people and its space, made in one transaction through the services that own
each part, with their checks and audit. Changing, renaming and deleting a team is the
group's (`modules/groups`); the space it belongs to is the space's (`spaces/teams.py`)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.pagination import Page, PageParams, decode_key_cursor, encode_key_cursor
from app.core.principal import Principal
from app.modules.groups.models import Group
from app.modules.groups.repository import GroupRepository
from app.modules.groups.schemas import GroupCreate
from app.modules.groups.service import GroupService
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.service import SpaceService
from app.modules.spaces.teams import SpaceTeams
from app.modules.teams.schemas import TeamCreate


class TeamService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(self, actor: Actor, params: PageParams) -> Page[Group]:
        """Every team by name, for whoever may look people up (`directory.read`)."""
        await require(self.session, actor, Action.DIRECTORY_READ)
        after = decode_key_cursor(params.cursor) if params.cursor else None
        rows = await GroupRepository(self.session).teams(actor.org_id, after, params.limit + 1)
        items = rows[: params.limit]
        last = items[-1] if len(rows) > params.limit else None
        return Page[Group](
            items=[group for group, _ in items],
            next_cursor=encode_key_cursor(last[1], last[0].id) if last else None,
        )

    async def create(self, actor: Actor, data: TeamCreate) -> tuple[Group, Space | None]:
        """The maker of a new space manages it; an existing one takes `space.manage`."""
        await require(self.session, actor, Action.GROUP_MANAGE)
        if data.space_id is not None:
            # Before the groups are locked, as every change of a space: an administrator's
            # access writes its audit entry here, and two requests of theirs would wait
            # for each other in a circle.
            await require(self.session, actor, Action.SPACE_MANAGE, data.space_id)
        groups = GroupService(self.session)
        made = GroupCreate(name=data.name, description=data.description, is_team=True)
        team = await groups.create(actor, made)
        for person_id in dict.fromkeys(data.member_ids):
            await groups.add_member(actor, team.id, Principal.user(person_id))
        if data.space_id is not None:
            teams = SpaceTeams(self.session)
            return team, await teams.take(actor, data.space_id, team, data.role)
        if not data.makes_space:
            return team, None
        spaces = SpaceService(self.session)
        return team, await spaces.create(
            actor, SpaceKind.TEAM, data.name, team_id=team.id, team_role=data.role
        )
