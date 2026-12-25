"""Which team a space belongs to (spec 2026-12-25-teams-design).

A team is a group that is kept as one (`Group.is_team`). It gives no right of its own:
what its people may do in a space comes from the group's membership there. So a space
belongs only to a team that is a member of it: placing one adds the membership, and a
team that leaves the space no longer holds it.

Lock order, on every path: the rights (`require`, which may write an administrator's
access to the audit), the organisation's groups (`GroupRepository.lock_writes`),
the space's row, its memberships."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.access_events import access_changed
from app.core.errors import Conflict, NotFound
from app.core.permissions import SpaceRole
from app.core.principal import Principal
from app.modules.audit.recorder import changes, record
from app.modules.groups.models import Group
from app.modules.groups.repository import GroupRepository
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.repository import SpaceRepository


class SpaceTeams:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.spaces = SpaceRepository(session)
        self.groups = GroupRepository(session)

    async def of(self, org_id: uuid.UUID, spaces: Sequence[Space]) -> dict[uuid.UUID, Group]:
        """The teams the spaces belong to, by id."""
        ids = {s.team_id for s in spaces if s.team_id is not None}
        return {g.id: g for g in await self.groups.named(org_id, ids)} if ids else {}

    async def held(self, org_id: uuid.UUID, team_id: uuid.UUID) -> Group:
        """The team, with the organisation's group changes locked: call it before the
        space's row is. A plain group answers like an unknown id."""
        await self.groups.lock_writes(org_id)
        group = await self.groups.get_current(org_id, team_id)
        if group is None or not group.is_team:
            raise NotFound(code="teams.not_found")
        return group

    async def place(
        self, actor: Actor, space: Space, team: Group | None, role: SpaceRole = SpaceRole.EDITOR
    ) -> None:
        """Give the locked space to the team (None: to none). A team that is no member
        yet becomes one with `role`; a membership it has stays as it is."""
        if team is None:
            space.team_id = None
            return
        if space.kind == SpaceKind.PERSONAL:
            raise Conflict(code="spaces.personal_no_team")
        space.team_id = team.id
        principal = Principal.group(team.id)
        if await self.spaces.add_member(space.id, principal, role):
            details = {"member_type": principal.type, "member_id": str(team.id), "role": role}
            await record(self.session, actor, "space.member_set", "space", space.id, details)
            people = await self.groups.user_ids(team.id)
            await access_changed(self.session, actor, people, space_id=space.id)

    async def take(self, actor: Actor, space_id: uuid.UUID, team: Group, role: SpaceRole) -> Space:
        """An existing space for a team just made (its group changes are locked). One
        that another team has stays with it."""
        await require(self.session, actor, Action.SPACE_MANAGE, space_id)
        space = await self.spaces.get_for_update(actor.org_id, space_id)
        if space is None:  # only if it went away after the permission check
            raise NotFound(code="space.not_found")
        if space.team_id is not None:
            raise Conflict(code="spaces.team_taken")
        await self.place(actor, space, team, role)
        await self._moved(actor, space, before=None)
        return space

    async def left(self, actor: Actor, space: Space, group_id: uuid.UUID) -> None:
        """The group is no longer a member of the locked space."""
        if space.team_id == group_id:
            space.team_id = None
            await self._moved(actor, space, before=group_id)

    async def release(self, actor: Actor, team_id: uuid.UUID) -> None:
        """The team is one no longer, or goes: its spaces belong to none (its group
        changes are locked)."""
        gone = {"changes": {"team_id": {"from": str(team_id), "to": None}}}
        for space_id in await self.spaces.release_team(actor.org_id, team_id):
            await record(self.session, actor, "space.updated", "space", space_id, gone)

    async def _moved(self, actor: Actor, space: Space, *, before: uuid.UUID | None) -> None:
        space.version += 1
        await self.session.flush()
        details = {"changes": changes({"team_id": before}, space)}
        await record(self.session, actor, "space.updated", "space", space.id, details)
