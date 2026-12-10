"""The target of a Drive link as a route or a link names it (plan M11 task 4, I4): read
(the target's own 404 when unseen: `page.not_found`, `ticket.not_found`,
`space.not_found`; an admin's look audited by the target's own check) or changed (a
page `page.edit`, a ticket `ticket.edit`, the space itself `drive.moderate`; 403
otherwise). With `lock` the target is held until the transaction ends: the page's or
the ticket's row, the space by an advisory lock `drive-links:<space id>` (its row is
everyone's), so a target's links are counted under it (M11's lock order: the target
before `drive_link`)."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.repository import advisory_xact_lock
from app.modules.drive.link_models import Target, TargetKind
from app.modules.tickets import base as tickets
from app.modules.tickets.models import WorkItem
from app.modules.wiki.visibility import PageReader


@dataclass(frozen=True, slots=True)
class Resolved:
    kind: TargetKind
    id: uuid.UUID  # the page's, the ticket's or the space's id
    space_id: uuid.UUID
    ticket: WorkItem | None = None  # a ticket target, for its timeline


async def readable(session: AsyncSession, actor: Actor, target: Target) -> Resolved:
    if target.kind == TargetKind.PAGE:
        assert isinstance(target.ref, uuid.UUID)
        page = await PageReader(session).readable(actor, target.ref)
        return Resolved(TargetKind.PAGE, page.id, page.space_id)
    if target.kind == TargetKind.TICKET:
        assert isinstance(target.ref, int)
        repo = tickets.ticket_repository(session, actor)
        ticket = await tickets.readable(session, actor, repo, target.ref)
        return Resolved(TargetKind.TICKET, ticket.id, ticket.space_id, ticket)
    assert isinstance(target.ref, uuid.UUID)
    await require(session, actor, Action.SPACE_READ, target.ref)
    return Resolved(TargetKind.SPACE, target.ref, target.ref)


async def editable(
    session: AsyncSession, actor: Actor, target: Target, *, lock: bool = False
) -> Resolved:
    if target.kind == TargetKind.PAGE:
        assert isinstance(target.ref, uuid.UUID)
        reader = PageReader(session)
        page = await reader.readable(actor, target.ref, lock=lock)
        await reader.require_in_space(actor, Action.PAGE_EDIT, page)
        return Resolved(TargetKind.PAGE, page.id, page.space_id)
    if target.kind == TargetKind.TICKET:
        assert isinstance(target.ref, int)
        if lock:
            _, ticket = await tickets.editable(session, actor, target.ref)
        else:
            repo = tickets.ticket_repository(session, actor)
            ticket = await tickets.readable(session, actor, repo, target.ref)
            await require(session, actor, Action.TICKET_EDIT, ticket.space_id)
        return Resolved(TargetKind.TICKET, ticket.id, ticket.space_id, ticket)
    assert isinstance(target.ref, uuid.UUID)
    await require(session, actor, Action.SPACE_READ, target.ref)
    await require(session, actor, Action.DRIVE_MODERATE, target.ref)
    if lock:
        await advisory_xact_lock(session, f"drive-links:{target.ref}")
    return Resolved(TargetKind.SPACE, target.ref, target.ref)
