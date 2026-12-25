import uuid
from collections.abc import Collection
from typing import NamedTuple

from sqlalchemy import delete, func, literal, select, tuple_
from sqlalchemy.dialects.postgresql import insert

from app.core.principal import Principal, PrincipalType
from app.core.repository import BaseRepository, advisory_xact_lock
from app.modules.groups.models import Group, GroupMember
from app.modules.users.models import User


class NamedGroupMember(NamedTuple):
    member: GroupMember
    name: str


class GroupRepository(BaseRepository[Group]):
    model = Group

    async def lock_writes(self, org_id: uuid.UUID) -> None:
        """Serialise changes to an organisation's groups (name check, version check)."""
        await advisory_xact_lock(self.session, f"groups:{org_id}")

    async def get_current(self, org_id: uuid.UUID, group_id: uuid.UUID) -> Group | None:
        """The row as committed now, even if this session loaded it earlier."""
        stmt = (
            select(Group)
            .where(Group.org_id == org_id, Group.id == group_id)
            .execution_options(populate_existing=True)
        )
        return await self.session.scalar(stmt)

    async def get_by_name(self, org_id: uuid.UUID, name: str) -> Group | None:
        return await self.session.scalar(
            select(Group).where(Group.org_id == org_id, Group.name == name)
        )

    async def page(self, org_id: uuid.UUID, after: uuid.UUID | None, limit: int) -> list[Group]:
        stmt = select(Group).where(Group.org_id == org_id).order_by(Group.id).limit(limit)
        if after is not None:
            stmt = stmt.where(Group.id > after)
        return list((await self.session.scalars(stmt)).all())

    async def named(self, org_id: uuid.UUID, ids: Collection[uuid.UUID]) -> list[Group]:
        stmt = select(Group).where(Group.org_id == org_id, Group.id.in_(ids))
        return list((await self.session.scalars(stmt)).all())

    async def teams(
        self, org_id: uuid.UUID, after: tuple[str, uuid.UUID] | None, limit: int
    ) -> list[tuple[Group, str]]:
        """The organisation's teams by name, each with the sort key."""
        key = func.lower(Group.name)
        stmt = select(Group, key).where(Group.org_id == org_id, Group.is_team)
        if after is not None:
            stmt = stmt.where(tuple_(key, Group.id) > tuple_(literal(after[0]), after[1]))
        rows = await self.session.execute(stmt.order_by(key, Group.id).limit(limit))
        return [(group, name) for group, name in rows]

    async def member_page(
        self, group_id: uuid.UUID, after: uuid.UUID | None, limit: int
    ) -> list[NamedGroupMember]:
        """With each person's display name (people only in M1)."""
        name = (
            select(User.name)
            .where(GroupMember.member_type == PrincipalType.USER, User.id == GroupMember.member_id)
            .scalar_subquery()
        )
        stmt = (
            select(GroupMember, func.coalesce(name, ""))
            .where(GroupMember.group_id == group_id)
            .order_by(GroupMember.member_id)
            .limit(limit)
        )
        if after is not None:
            stmt = stmt.where(GroupMember.member_id > after)
        rows = (await self.session.execute(stmt)).all()
        return [NamedGroupMember(m, n) for m, n in rows]

    async def add_member(self, group_id: uuid.UUID, principal: Principal) -> bool:
        """Idempotent, also under concurrent requests; True if the member is new."""
        stmt = (
            insert(GroupMember)
            .values(group_id=group_id, member_type=principal.type, member_id=principal.id)
            .on_conflict_do_nothing()
            .returning(GroupMember.member_id)
        )
        return (await self.session.execute(stmt)).first() is not None

    async def remove_member(self, group_id: uuid.UUID, principal: Principal) -> bool:
        stmt = (
            delete(GroupMember)
            .where(
                GroupMember.group_id == group_id,
                GroupMember.member_type == principal.type,
                GroupMember.member_id == principal.id,
            )
            .returning(GroupMember.member_id)
        )
        return (await self.session.execute(stmt)).first() is not None

    async def user_ids(self, group_id: uuid.UUID) -> list[uuid.UUID]:
        """The people in the group."""
        stmt = select(GroupMember.member_id).where(
            GroupMember.group_id == group_id, GroupMember.member_type == PrincipalType.USER
        )
        return list((await self.session.scalars(stmt)).all())

    async def group_ids_for(self, principal: Principal) -> frozenset[uuid.UUID]:
        stmt = select(GroupMember.group_id).where(
            GroupMember.member_type == principal.type, GroupMember.member_id == principal.id
        )
        return frozenset((await self.session.scalars(stmt)).all())
