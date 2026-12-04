"""The calendar's proposing and writing tools by name (plan M10 task 19), called with
a tool context (`factories_agent_calendar.ctx_in`), and what they wrote."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.agents.toolbox import calendar_write_args as args
from app.modules.agents.toolbox import calendar_writing as tools
from app.modules.agents.toolbox.base import ToolContext
from app.modules.calendars.event_models import CalendarEvent
from app.modules.calendars.proposal_models import CalendarEventProposal
from app.runtime.loop import ToolResult

# One hour on 10 December 2026, 10:00 in Berlin.
WHEN = {
    "starts_at": "2026-12-10T10:00:00+01:00",
    "ends_at": "2026-12-10T11:00:00+01:00",
    "time_zone": "Europe/Berlin",
}


def person(user_id: object) -> dict[str, str]:
    return {"type": "user", "id": str(user_id)}


def address(email: str) -> dict[str, str]:
    return {"type": "email", "email": email}


def _event(calendar_id: object, fields: dict[str, Any]) -> dict[str, Any]:
    return {"calendar_id": str(calendar_id), "title": "Planung", **WHEN, **fields}


async def propose(ctx: ToolContext, calendar_id: object, **fields: Any) -> ToolResult:
    body = args.ProposeEventArgs.model_validate(_event(calendar_id, fields))
    return await tools.propose_event(ctx, body)


async def create(ctx: ToolContext, calendar_id: object, **fields: Any) -> ToolResult:
    body = args.CreateEventArgs.model_validate(_event(calendar_id, fields))
    return await tools.create_event(ctx, body)


async def update(ctx: ToolContext, event_id: object, version: int, **fields: Any) -> ToolResult:
    body = args.UpdateEventArgs.model_validate(
        {"event_id": str(event_id), "version": version, **fields}
    )
    return await tools.update_event(ctx, body)


async def invite_external(
    ctx: ToolContext, event_id: object, version: int, *emails: str
) -> ToolResult:
    body = args.InviteExternalArgs.model_validate(
        {"event_id": str(event_id), "version": version, "addresses": [{"email": e} for e in emails]}
    )
    return await tools.invite_external(ctx, body)


def made_id(result: ToolResult) -> uuid.UUID:
    """The id a tool's result names (`… id=<uuid> …`)."""
    assert not result.failed, result.text
    return uuid.UUID(result.text.split("id=", 1)[1].split(" ", 1)[0].rstrip(".;"))


async def proposals(session: AsyncSession) -> list[CalendarEventProposal]:
    stmt = select(CalendarEventProposal).order_by(CalendarEventProposal.id)
    stmt = stmt.execution_options(populate_existing=True)
    return list((await session.scalars(stmt)).all())


async def by_run(session: AsyncSession, run_id: uuid.UUID) -> list[CalendarEvent]:
    """The live event rows the run made (the AI mark)."""
    stmt = (
        select(CalendarEvent)
        .where(CalendarEvent.created_by_run_id == run_id, CalendarEvent.deleted_at.is_(None))
        .order_by(CalendarEvent.id)
        .execution_options(populate_existing=True)
    )
    return list((await session.scalars(stmt)).all())
