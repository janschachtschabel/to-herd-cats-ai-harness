"""The filters of a ticket list (`listing.Filters`) as SQL (`TicketRepository.page`
and the views' repository)."""

import uuid
from typing import Any

from sqlalchemy import Select, cast, func, literal, or_, select
from sqlalchemy.dialects.postgresql import REGCONFIG

from app.core.principal import PrincipalType
from app.modules.tags.models import SubjectType, Tagging
from app.modules.tickets.listing import Filters
from app.modules.tickets.models import TicketStatus, WorkItem

_GERMAN = cast(literal("german"), REGCONFIG)
_SIMPLE = cast(literal("simple"), REGCONFIG)


def _tagged(tag_id: uuid.UUID) -> Select[uuid.UUID]:
    """The tickets carrying the tag (SQL)."""
    return select(Tagging.subject_id).where(
        Tagging.subject_type == SubjectType.TICKET, Tagging.tag_id == tag_id
    )


def filtered[S: Select[*tuple[Any, ...]]](stmt: S, f: Filters) -> S:
    """`stmt` (over `work_item`; joined with its status for a category filter)
    narrowed by the filters."""
    if f.space_id is not None:
        stmt = stmt.where(WorkItem.space_id == f.space_id)
    if f.status_categories:
        stmt = stmt.where(TicketStatus.category.in_(f.status_categories))
    if f.status_id is not None:
        stmt = stmt.where(WorkItem.status_id == f.status_id)
    if f.assignee_id is not None:
        stmt = stmt.where(
            WorkItem.assignee_type == PrincipalType.USER, WorkItem.assignee_id == f.assignee_id
        )
    if f.agent_assignee_id is not None:
        stmt = stmt.where(
            WorkItem.assignee_type == PrincipalType.AGENT,
            WorkItem.assignee_id == f.agent_assignee_id,
        )
    if f.unassigned:
        stmt = stmt.where(WorkItem.assignee_id.is_(None))
    if f.reporter_id is not None:
        stmt = stmt.where(
            WorkItem.reporter_type == PrincipalType.USER, WorkItem.reporter_id == f.reporter_id
        )
    if f.kind is not None:
        stmt = stmt.where(WorkItem.kind == f.kind)
    if f.priority is not None:
        stmt = stmt.where(WorkItem.priority == f.priority)
    if f.parent_id is not None:
        stmt = stmt.where(WorkItem.parent_id == f.parent_id)
    if f.due_before is not None:
        stmt = stmt.where(WorkItem.due_on < f.due_before)
    if f.changed_since is not None:
        stmt = stmt.where(WorkItem.updated_at >= f.changed_since)
    if f.epic_id is not None:
        stories = select(WorkItem.id).where(WorkItem.parent_id == f.epic_id)
        stmt = stmt.where(or_(WorkItem.parent_id == f.epic_id, WorkItem.parent_id.in_(stories)))
    if f.sprint_id is not None:
        stmt = stmt.where(WorkItem.sprint_id == f.sprint_id)
    if f.backlog:
        stmt = stmt.where(WorkItem.sprint_id.is_(None))
    for tag_id in f.tag_ids:  # every one of them
        stmt = stmt.where(WorkItem.id.in_(_tagged(tag_id)))
    if f.q is not None:
        query = func.websearch_to_tsquery(_GERMAN, f.q).op("||")(
            func.websearch_to_tsquery(_SIMPLE, f.q)
        )
        stmt = stmt.where(WorkItem.search_tsv.op("@@")(query))
    return stmt
