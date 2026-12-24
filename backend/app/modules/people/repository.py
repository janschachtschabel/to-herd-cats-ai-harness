import uuid

from sqlalchemy import and_, func, literal, or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User


class PeopleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def search(
        self, org_id: uuid.UUID, text: str, after: tuple[str, uuid.UUID] | None, limit: int
    ) -> list[tuple[User, str]]:
        """Active people whose name or position contains `text` (`%` and `_` literally),
        by name, each with the sort key. Never by e-mail address: members must not probe
        them."""
        key = func.lower(User.name)
        stmt = select(User, key).where(
            User.org_id == org_id,
            User.is_active.is_(True),
            or_(
                User.name.icontains(text, autoescape=True),
                User.position.icontains(text, autoescape=True),
            ),
        )
        if after is not None:
            stmt = stmt.where(tuple_(key, User.id) > tuple_(literal(after[0]), after[1]))
        rows = await self.session.execute(stmt.order_by(key, User.id).limit(limit))
        return [(user, name) for user, name in rows]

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
