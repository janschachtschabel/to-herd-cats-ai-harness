"""The wiki care's outbox handler, imported by `app/worker/handlers.py`; in the delivery's
transaction, never committing itself.

- `wiki_care_import`: an import tells no event rule of its pages and files, so it brings the
  regular check of the agent that keeps the space forward, once: due `SOON` after the import,
  then on its own days again. A check that is paused, deleted or no longer a recurring task
  stays as it is. Handed over again, the event finds the check due already."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import Event
from app.modules.automations import live
from app.modules.wiki.events import SPACE_IMPORTED
from app.modules.wiki_care.repository import CareRepository
from app.worker.registry import handler

SOON = timedelta(minutes=15)  # files are converted meanwhile, several imports become one run


@handler([SPACE_IMPORTED], "wiki_care_import")
async def wiki_care_import(session: AsyncSession, event: Event) -> None:
    if event.space_id is None:
        return
    check = await CareRepository(session, event.org_id).check_of(event.space_id)
    due = event.created_at + SOON
    if check is None or (check.next_due_at is not None and check.next_due_at <= due):
        return
    check.next_due_at = due
    await session.flush()
    await live.fired(session, check)
