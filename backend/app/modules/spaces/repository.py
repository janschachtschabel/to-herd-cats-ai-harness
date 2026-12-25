import uuid
from collections.abc import Sequence
from typing import NamedTuple

from sqlalchemy import (
    ColumnElement,
    Select,
    and_,
    case,
    delete,
    exists,
    false,
    func,
    or_,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import insert

from app.core.permissions import SpaceRole
from app.core.principal import Principal, PrincipalType
from app.core.repository import BaseRepository
from app.modules.agents.models import Agent
from app.modules.groups.models import Group
from app.modules.spaces.models import Space, SpaceKind, SpaceMember
from app.modules.users.models import User


class NamedMember(NamedTuple):
    member: SpaceMember
    name: str


def _member_name() -> ColumnElement[str]:
    """The display name of a membership's person, group or agent (correlated)."""
    user = select(User.name).where(
        SpaceMember.member_type == PrincipalType.USER, User.id == SpaceMember.member_id
    )
    group = select(Group.name).where(
        SpaceMember.member_type == PrincipalType.GROUP, Group.id == SpaceMember.member_id
    )
    agent = select(Agent.name).where(
        SpaceMember.member_type == PrincipalType.AGENT, Agent.id == SpaceMember.member_id
    )
    return func.coalesce(
        user.scalar_subquery(), group.scalar_subquery(), agent.scalar_subquery(), ""
    )


def held_by(principals: Sequence[Principal]) -> ColumnElement[bool]:
    """Membership rows of any of `principals` (none: matches nothing)."""
    return or_(
        false(),
        *[
            (SpaceMember.member_type == p.type) & (SpaceMember.member_id == p.id)
            for p in principals
        ],
    )


class SpaceRepository(BaseRepository[Space]):
    model = Space

    async def general_exists(self, org_id: uuid.UUID, name: str) -> bool:
        """Whether the organisation has an open space of that name (bootstrap's)."""
        stmt = select(
            exists().where(Space.org_id == org_id, Space.kind == SpaceKind.OPEN, Space.name == name)
        )
        return bool(await self.session.scalar(stmt))

    async def get_for_update(self, org_id: uuid.UUID, space_id: uuid.UUID) -> Space | None:
        """The row as committed now, locked against other changes until the transaction
        ends (`FOR NO KEY UPDATE`: a row that refers to the space may still be written, so
        a changed AI policy, which waits for the index jobs of open writers, never waits
        in a circle with one; review M5 RA11-6)."""
        stmt = (
            select(Space)
            .where(Space.org_id == org_id, Space.id == space_id)
            .with_for_update(key_share=True)
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(stmt)

    async def get_personal(self, org_id: uuid.UUID, user_id: uuid.UUID) -> Space | None:
        stmt = select(Space).where(Space.org_id == org_id, Space.owner_user_id == user_id)
        return await self.session.scalar(stmt)

    async def rename_personal(
        self, org_id: uuid.UUID, user_id: uuid.UUID, before: str, after: str
    ) -> None:
        """A person's own space goes by their name until somebody names it otherwise."""
        stmt = (
            update(Space)
            .where(
                Space.org_id == org_id,
                Space.kind == SpaceKind.PERSONAL,
                Space.owner_user_id == user_id,
                Space.name == before,
            )
            .values(name=after, version=Space.version + 1)
        )
        await self.session.execute(stmt)

    async def page_among(
        self,
        ids: Select[uuid.UUID],
        after: uuid.UUID | None,
        limit: int,
        *,
        own_of: uuid.UUID,
        others_personal: bool = True,
    ) -> list[Space]:
        """A page of the spaces in `ids`; the own space of `own_of` first (it is
        as young as its person, and would hide behind a page of older ones), the rest by
        id. Without `others_personal`, personal spaces of anyone else are left out."""
        own = and_(Space.kind == SpaceKind.PERSONAL, Space.owner_user_id == own_of)
        own_first = case((own, 0), else_=1)
        stmt = select(Space).where(Space.id.in_(ids)).order_by(own_first, Space.id).limit(limit)
        if after is not None:
            passed = select(Space.id).where(own, Space.id == after).exists()
            stmt = stmt.where(own_first == 1, or_(passed, Space.id > after))
        if not others_personal:
            stmt = stmt.where(or_(Space.kind != SpaceKind.PERSONAL, own))
        return list((await self.session.scalars(stmt)).all())

    async def member_page(
        self,
        space_id: uuid.UUID,
        after: uuid.UUID | None,
        limit: int,
        *,
        with_agents: bool = True,
    ) -> list[NamedMember]:
        stmt = (
            select(SpaceMember, _member_name())
            .where(SpaceMember.space_id == space_id)
            .order_by(SpaceMember.member_id)
            .limit(limit)
        )
        if not with_agents:
            stmt = stmt.where(SpaceMember.member_type != PrincipalType.AGENT)
        if after is not None:
            stmt = stmt.where(SpaceMember.member_id > after)
        return [NamedMember(m, name) for m, name in (await self.session.execute(stmt)).all()]

    async def set_member(
        self, space_id: uuid.UUID, principal: Principal, role: SpaceRole
    ) -> SpaceMember:
        """Add or change a membership; safe under concurrent requests."""
        stmt = (
            insert(SpaceMember)
            .values(
                space_id=space_id, member_type=principal.type, member_id=principal.id, role=role
            )
            .on_conflict_do_update(
                index_elements=["space_id", "member_type", "member_id"], set_={"role": role}
            )
            .returning(SpaceMember)
            .execution_options(populate_existing=True)
        )
        return (await self.session.scalars(stmt)).one()

    async def add_member(self, space_id: uuid.UUID, principal: Principal, role: SpaceRole) -> bool:
        """A new membership; one that exists stays as it is (False)."""
        stmt = (
            insert(SpaceMember)
            .values(
                space_id=space_id, member_type=principal.type, member_id=principal.id, role=role
            )
            .on_conflict_do_nothing()
            .returning(SpaceMember.member_id)
        )
        return (await self.session.execute(stmt)).first() is not None

    async def release_team(self, org_id: uuid.UUID, team_id: uuid.UUID) -> Sequence[uuid.UUID]:
        """The team's spaces, which belong to none any more (locked in id order)."""
        held = (
            select(Space.id)
            .where(Space.org_id == org_id, Space.team_id == team_id)
            .order_by(Space.id)
            .with_for_update(key_share=True)
        )
        ids = (await self.session.scalars(held)).all()
        if ids:
            await self.session.execute(
                update(Space)
                .where(Space.id.in_(ids))
                .values(team_id=None, version=Space.version + 1)
            )
        return ids

    async def remove_member(self, space_id: uuid.UUID, principal: Principal) -> bool:
        stmt = (
            delete(SpaceMember)
            .where(SpaceMember.space_id == space_id, held_by([principal]))
            .returning(SpaceMember.member_id)
        )
        return (await self.session.execute(stmt)).first() is not None

    async def delete_memberships_of(self, principal: Principal) -> None:
        await self.session.execute(delete(SpaceMember).where(held_by([principal])))
