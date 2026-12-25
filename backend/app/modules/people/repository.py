import uuid
from collections.abc import Sequence

from sqlalchemy import and_, func, literal, or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import PrincipalType
from app.modules.groups.models import Group, GroupMember
from app.modules.users.models import User


class PeopleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def search(
        self,
        org_id: uuid.UUID,
        text: str,
        after: tuple[str, uuid.UUID] | None,
        limit: int,
        *,
        team_id: uuid.UUID | None = None,
    ) -> list[tuple[User, str]]:
        """Active people whose name or position contains `text` (`%` and `_` literally),
        by name, each with the sort key. Never by e-mail address: members must not probe
        them. With `team_id` only who is in that team (a plain group: nobody)."""
        key = func.lower(User.name)
        stmt = select(User, key).where(
            User.org_id == org_id,
            User.is_active.is_(True),
            or_(
                User.name.icontains(text, autoescape=True),
                User.position.icontains(text, autoescape=True),
            ),
        )
        if team_id is not None:
            stmt = stmt.where(
                User.id.in_(
                    select(GroupMember.member_id)
                    .join(Group, Group.id == GroupMember.group_id)
                    .where(
                        Group.org_id == org_id,
                        Group.id == team_id,
                        Group.is_team,
                        GroupMember.member_type == PrincipalType.USER,
                    )
                )
            )
        if after is not None:
            stmt = stmt.where(tuple_(key, User.id) > tuple_(literal(after[0]), after[1]))
        rows = await self.session.execute(stmt.order_by(key, User.id).limit(limit))
        return [(user, name) for user, name in rows]

    async def teams_of(
        self, org_id: uuid.UUID, user_ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, list[Group]]:
        """The teams each person is in, by name. Plain groups are left out: who is in one
        is the administrators' to know and may be confidential."""
        stmt = (
            select(GroupMember.member_id, Group)
            .join(Group, Group.id == GroupMember.group_id)
            .where(
                Group.org_id == org_id,
                Group.is_team,
                GroupMember.member_type == PrincipalType.USER,
                GroupMember.member_id.in_(user_ids),
            )
            .order_by(func.lower(Group.name), Group.id)
        )
        found: dict[uuid.UUID, list[Group]] = {}
        for user_id, group in await self.session.execute(stmt):
            found.setdefault(user_id, []).append(group)
        return found

    async def get(self, org_id: uuid.UUID, user_id: uuid.UUID) -> User | None:
        """An active or deactivated person; nobody who still waits for approval."""
        return await self.session.scalar(
            select(User).where(
                and_(
                    User.org_id == org_id,
                    User.id == user_id,
                    User.awaiting_approval_since.is_(None),
                )
            )
        )
