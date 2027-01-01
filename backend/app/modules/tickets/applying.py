"""Writing a change's values onto a ticket's row (for `service.py`, which judged them)."""

from typing import Any

from app.core.principal import Principal
from app.modules.tickets.events import Changes, Field
from app.modules.tickets.models import WorkItem


def assignee_of(ticket: WorkItem) -> Principal | None:
    if ticket.assignee_type is None or ticket.assignee_id is None:
        return None
    return Principal(ticket.assignee_type, ticket.assignee_id)


def apply(ticket: WorkItem, values: dict[str, Any], changes: Changes) -> None:
    for name in (
        "title",
        "description_md",
        "kind",
        "status_id",
        "priority",
        "due_on",
        "parent_id",
        "sprint_id",
    ):
        if name in values:
            setattr(ticket, name, values[name])
    if Field.ASSIGNEE in changes:
        new = values["assignee"]
        ticket.assignee_type = new.type if new else None
        ticket.assignee_id = new.id if new else None
