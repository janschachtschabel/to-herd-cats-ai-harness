"""Who moderates a space now, for telling (page proposals, paused calendar
subscriptions, Drive connections that need a new consent): the active people who
moderate it through a membership of their own or of a group (`moderator` or `admin`)
and hold that role there now. System admins without such a membership are left out:
they moderate everywhere and would hear of every space's matters."""

import uuid

from sqlalchemy import exists, literal, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access_repository import person_holds_role
from app.core.permissions import SpaceRole
from app.core.principal import PrincipalType
from app.modules.groups.models import GroupMember
from app.modules.spaces.models import SpaceMember
from app.modules.users.models import User

MODERATING = (SpaceRole.MODERATOR, SpaceRole.ADMIN)


async def space_moderators(
    session: AsyncSession, org_id: uuid.UUID, space_id: uuid.UUID
) -> list[uuid.UUID]:
    """Their ids, in id order."""
    direct = exists().where(
        SpaceMember.space_id == space_id,
        SpaceMember.member_type == PrincipalType.USER,
        SpaceMember.member_id == User.id,
        SpaceMember.role.in_(MODERATING),
    )
    through_group = exists().where(
        SpaceMember.space_id == space_id,
        SpaceMember.member_type == PrincipalType.GROUP,
        SpaceMember.role.in_(MODERATING),
        GroupMember.group_id == SpaceMember.member_id,
        GroupMember.member_type == PrincipalType.USER,
        GroupMember.member_id == User.id,
    )
    stmt = (
        select(User.id)
        .where(
            User.org_id == org_id,
            or_(direct, through_group),
            person_holds_role(literal(space_id), SpaceRole.MODERATOR),
        )
        .order_by(User.id)
    )
    return list((await session.scalars(stmt)).all())
