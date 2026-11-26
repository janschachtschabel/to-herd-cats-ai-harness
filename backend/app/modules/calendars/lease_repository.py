"""Claiming due rows for a worker with a lease (plan M10 decisions 11 and 13): the
subscriptions' fetch loop (task 8b) and the linked calendars' sync loop (task 13b).

`claim` takes up to `limit` rows that are due (the model's `due(now)`) and not leased
(`leased_until` empty or past), oldest due first, with `FOR UPDATE SKIP LOCKED`, and
leases them until `now + lease` in one statement: two workers never take one row, and
a row whose worker died is taken again once its lease ran out. The caller commits at
once (no transaction stays open while it works the rows) and, when it finishes a row,
checks that the lease it set is still the row's (`leased_until`), so a worker that
outlived its lease writes nothing.
"""

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession


async def claim(
    session: AsyncSession, model: Any, *, now: datetime, lease: timedelta, limit: int
) -> list[tuple[uuid.UUID, datetime]]:
    """The ids claimed, each with the lease set on it (`leased_until`). `model`: a
    mapped class with the columns `id` and `leased_until` and the class methods
    `due(now)` (when a row is due, SQL) and `due_order()` (oldest due first)."""
    until = now + lease
    picked = (
        select(model.id)
        .where(
            model.due(now),
            or_(model.leased_until.is_(None), model.leased_until <= now),
        )
        .order_by(model.due_order())
        .limit(limit)
        .with_for_update(skip_locked=True)
    )
    stmt = (
        update(model)
        .where(model.id.in_(picked.scalar_subquery()))
        .values(leased_until=until)
        .returning(model.id)
        .execution_options(synchronize_session=False)
    )
    return [(row_id, until) for row_id in (await session.scalars(stmt)).all()]
