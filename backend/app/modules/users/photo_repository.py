import uuid

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import PersonPhoto


class PhotoRepository:
    """People's pictures. Whoever writes one holds the person's row."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, org_id: uuid.UUID, user_id: uuid.UUID) -> bytes | None:
        stmt = select(PersonPhoto.data).where(
            PersonPhoto.org_id == org_id, PersonPhoto.user_id == user_id
        )
        return await self.session.scalar(stmt)

    async def put(self, org_id: uuid.UUID, user_id: uuid.UUID, data: bytes | None) -> None:
        """The person's one picture; None removes it."""
        if data is None:
            await self.session.execute(
                delete(PersonPhoto).where(
                    PersonPhoto.org_id == org_id, PersonPhoto.user_id == user_id
                )
            )
            return
        row = insert(PersonPhoto).values(user_id=user_id, org_id=org_id, data=data)
        await self.session.execute(
            row.on_conflict_do_update(
                index_elements=[PersonPhoto.user_id], set_={"data": row.excluded.data}
            )
        )
