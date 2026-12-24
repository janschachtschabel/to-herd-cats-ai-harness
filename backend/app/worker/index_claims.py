"""Claiming a job of the semantic index and giving it back (`worker/indexing.py`): the
attempt is counted with the claim, so a source that takes the whole process down (no
memory for the model) uses its attempts up too (audit AU1-5), as the conversion queue
counts at its begin."""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.core.db import Database
from app.modules.calendars.lease_repository import claim
from app.modules.search.chunk_models import IndexJob, IndexState
from app.modules.search.index_repository import IndexRepository, of_model


@dataclass
class Claimed:
    id: uuid.UUID
    until: datetime
    version: int
    used_up: bool = False  # its attempts ended with their process: only to be given up


async def claimed(
    database: Database, model: str, now: datetime, lease: timedelta
) -> Claimed | None:
    """The next due job of the generations `model` built (first) or builds, leased."""
    async with database.session_factory() as session, session.begin():
        for state in (IndexState.READY, IndexState.BUILDING):
            found = await claim(
                session, IndexJob, now=now, lease=lease, limit=1, among=of_model(model, state)
            )
            if found:
                begun = await IndexRepository(session).begun(found[0][0], state)
                return Claimed(*found[0], used_up=not begun)
    return None


async def give_back(database: Database, job: Claimed) -> None:
    """The process stops in good order: due as before, nothing counted."""
    async with database.session_factory() as session, session.begin():
        await IndexRepository(session).stopped(job.id, job.until)
