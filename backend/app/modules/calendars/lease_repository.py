"""Claiming due rows for a worker with a lease (plan M10 decisions 11 and 13): the
subscriptions' fetch loop (task 8b) and the linked calendars' sync loop (task 13b).

`claim` takes up to `limit` rows that are due (the model's `due(now)`) and not leased
(`leased_until` empty or past), oldest due first, with `FOR UPDATE SKIP LOCKED`, and
leases them until `now + lease` in one statement: two workers never take one row, and
a row whose worker died is taken again once its lease ran out. The rows are picked once,
in a materialised CTE (`core/repository.locked_batch`): as an `IN (subquery)` PostgreSQL
ran the pick again per row where it took the table for empty, and leased every due row
(re-check M5 RC11-3). The caller commits at
once (no transaction stays open while it works the rows) and, when it finishes a row,
checks that the lease it set is still the row's (`leased_until`), so a worker that
outlived its lease writes nothing. Each row comes with the `version` it had when
claimed: a change between the claim and the caller's next read (a pause, say) is not
read as the row's own state (module review M10a, B-3).
"""

import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import ColumnElement, or_, select, true, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.repository import locked_batch


async def claim(
    session: AsyncSession,
    model: Any,
    *,
    now: datetime,
    lease: timedelta,
    limit: int,
    among: ColumnElement[bool] | None = None,
) -> list[tuple[uuid.UUID, datetime, int]]:
    """The ids claimed, each with the lease set on it (`leased_until`) and its
    `version`. `model`: a mapped class with the columns `id`, `leased_until` and
    `version` and the class methods
    `due(now)` (when a row is due, SQL) and `due_order()` (oldest due first; one
    ordering or a tuple of them, the conversion's ties by id). `among`:
    a further condition (the sync loop: the providers this worker serves)."""
    until = now + lease
    order = model.due_order()
    picked = locked_batch(
        select(model.id)
        .where(
            model.due(now),
            true() if among is None else among,
            or_(model.leased_until.is_(None), model.leased_until <= now),
        )
        .order_by(*(order if isinstance(order, tuple) else (order,)))
        .limit(limit)
        .with_for_update(skip_locked=True),
        "picked",
    )
    stmt = (
        update(model)
        .where(model.id.in_(select(picked.c[0])))
        .values(leased_until=until)
        .returning(model.id, model.version)
        .execution_options(synchronize_session=False)
    )
    return [(row_id, until, version) for row_id, version in (await session.execute(stmt)).all()]
