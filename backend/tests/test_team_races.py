"""Changes to a team while a space joins it or lets it go: they wait for each other in
one order (`spaces/teams.py`), never in a circle, and no space keeps a team that left."""

import asyncio
import uuid
from collections.abc import Awaitable

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, require
from app.core.actor import Actor
from app.core.errors import Conflict, NotFound
from app.core.permissions import SpaceRole
from app.core.principal import Principal, PrincipalType, SystemRole
from app.modules.groups.models import Group
from app.modules.groups.service import GroupService
from app.modules.spaces.models import Space, SpaceKind
from app.modules.spaces.repository import SpaceRepository
from app.modules.spaces.schemas import SpaceUpdate
from app.modules.spaces.service import SpaceService
from app.modules.teams.schemas import TeamCreate
from app.modules.teams.service import TeamService
from app.modules.users.repository import UserRepository
from tests.real_db import RealDb


async def _bench(db: RealDb, *, joined: bool) -> tuple[Actor, uuid.UUID, uuid.UUID]:
    """The owner, a team and a space that belongs to it or not."""
    async with db.database.session_factory() as s:
        owner = await UserRepository(s).get_by_email(db.org_id, db.owner_email)
        assert owner is not None
        team = Group(org_id=db.org_id, name="IT", is_team=True)
        s.add(team)
        await s.flush()
        held = team.id if joined else None
        space = Space(org_id=db.org_id, kind=SpaceKind.TEAM, name="Betrieb", team_id=held)
        s.add(space)
        await s.flush()
        if joined:
            principal = Principal.group(team.id)
            await SpaceRepository(s).set_member(space.id, principal, SpaceRole.EDITOR)
        await s.commit()
        actor = Actor(db.org_id, Principal.user(owner.id), SystemRole.OWNER, frozenset())
        return actor, team.id, space.id


async def _waits(first: AsyncSession, second: AsyncSession, change: Awaitable[object]) -> None:
    """`change`, made on `second`, waits for what `first` holds, then goes through."""

    async def run() -> None:
        await change
        await second.commit()

    task = asyncio.create_task(run())
    await asyncio.sleep(0.3)
    waited = not task.done()
    await first.commit()
    await task
    assert waited


async def test_a_space_joining_a_team_that_is_being_deleted_finds_none(real_db: RealDb) -> None:
    actor, team_id, space_id = await _bench(real_db, joined=False)
    factory = real_db.database.session_factory
    async with factory() as deleting, factory() as joining:
        await GroupService(deleting).delete(actor, team_id)
        update = SpaceService(joining).update(actor, space_id, SpaceUpdate(team_id=team_id), 1)
        with pytest.raises(NotFound):
            await _waits(deleting, joining, update)
    async with factory() as s:
        space = await s.get(Space, space_id)
        assert space is not None and space.team_id is None


async def test_deleting_a_team_waits_for_it_leaving_a_space(real_db: RealDb) -> None:
    actor, team_id, space_id = await _bench(real_db, joined=True)
    factory = real_db.database.session_factory
    async with factory() as leaving, factory() as deleting:
        service = SpaceService(leaving)
        await service.remove_member(actor, space_id, PrincipalType.GROUP, team_id)
        await _waits(leaving, deleting, GroupService(deleting).delete(actor, team_id))
    async with factory() as s:
        space = await s.get(Space, space_id)
        assert space is not None and (space.team_id, space.version) == (None, 2)
        assert await s.get(Group, team_id) is None


async def test_a_team_removed_while_the_space_joins_it_does_not_keep_the_space(
    real_db: RealDb,
) -> None:
    """The team is a member already, so joining writes no membership: only the space's row
    makes the removal wait, and lets it see what it ends."""
    actor, team_id, space_id = await _bench(real_db, joined=True)
    factory = real_db.database.session_factory
    async with factory() as s:
        space = await s.get(Space, space_id)
        assert space is not None
        space.team_id = None
        # The day's access entry stands already: nobody waits for that one.
        await require(s, actor, Action.SPACE_MANAGE, space_id)
        await s.commit()
    async with factory() as joining, factory() as leaving:
        await SpaceService(joining).update(actor, space_id, SpaceUpdate(team_id=team_id), 1)
        service = SpaceService(leaving)
        removal = service.remove_member(actor, space_id, PrincipalType.GROUP, team_id)
        await _waits(joining, leaving, removal)
    async with factory() as s:
        space = await s.get(Space, space_id)
        assert space is not None and space.team_id is None


async def test_an_admin_making_a_team_and_changing_its_space_at_once(real_db: RealDb) -> None:
    """Both write the administrator's access to the space first, the day's one entry: the
    later request waits there, holding nothing the earlier one needs."""
    actor, team_id, space_id = await _bench(real_db, joined=False)
    factory = real_db.database.session_factory
    async with factory() as changing, factory() as making:
        await require(changing, actor, Action.SPACE_MANAGE, space_id)
        data = TeamCreate(name="Vertrieb", space_id=space_id)
        making_it = asyncio.create_task(TeamService(making).create(actor, data))
        await asyncio.sleep(0.3)
        await SpaceService(changing).update(actor, space_id, SpaceUpdate(team_id=team_id), 1)
        await changing.commit()
        with pytest.raises(Conflict, match="team_taken"):
            await making_it
