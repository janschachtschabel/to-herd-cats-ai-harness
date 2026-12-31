"""A ticket reported from outside (plan M11 decision 18): the one way the system becomes
a ticket's reporter, used by the mail intake (task 15b).

`create_from_outside(session, org_id, space_id, *, title, description_md)` does what
`TicketService.create` does for a person (the organisation's next number, the space's
first open status, kind `task`, the `ticket.created` event with the ticket's thread,
the `ticket.created` audit), without anyone's rights: the caller has decided that the
space takes it (a team mailbox's intake, by `mail.moderate`). The reporter is
`Principal.system()`; the event's actor is the system too, so nobody's own rule and no
person's notification follows from it (`messaging/notifications.py` tells people only;
`ticket_hooks.people` names people only). `automatic`: a machine's
answer, whose event says so and starts no event rule. In the caller's transaction; `ValueError` for
a title or description the table refuses (the caller cuts them, `mail/quoting.py`)."""

import uuid

from sqlalchemy import literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.principal import Principal, SystemRole
from app.modules.audit.recorder import record
from app.modules.tickets.base import emit_change
from app.modules.tickets.events import TICKET_CREATED
from app.modules.tickets.models import (
    MAX_DESCRIPTION_CHARS,
    MAX_TITLE_CHARS,
    Priority,
    StatusCategory,
    TicketKind,
    WorkItem,
)
from app.modules.tickets.repository import TicketRepository, TicketScope
from app.modules.tickets.service import status_invalid
from app.modules.tickets.status_repository import StatusRepository, StatusScope


def system_actor(org_id: uuid.UUID) -> Actor:
    """The installation as the actor: no rights of its own, no groups."""
    return Actor(org_id, Principal.system(), SystemRole.MEMBER, frozenset())


async def create_from_outside(
    session: AsyncSession,
    org_id: uuid.UUID,
    space_id: uuid.UUID,
    *,
    title: str,
    description_md: str,
    automatic: bool = False,
) -> WorkItem:
    if not 1 <= len(title) <= MAX_TITLE_CHARS or "\x00" in title:
        raise ValueError("a ticket's title")
    if len(description_md) > MAX_DESCRIPTION_CHARS or "\x00" in description_md:
        raise ValueError("a ticket's description")
    actor = system_actor(org_id)
    the_space = select(literal(space_id))
    status = await StatusRepository(session, StatusScope(org_id, the_space)).first_of(
        space_id, StatusCategory.OPEN
    )
    if status is None:
        raise status_invalid()
    repo = TicketRepository(session, TicketScope(org_id, the_space))
    principal = Principal.system()
    ticket = await repo.add(
        WorkItem(
            org_id=org_id,
            space_id=space_id,
            number=await repo.next_number(),
            kind=TicketKind.TASK,
            title=title,
            description_md=description_md,
            status_id=status.id,
            priority=Priority.NORMAL,
            reporter_type=principal.type,
            reporter_id=principal.id,
        )
    )
    await emit_change(session, actor, TICKET_CREATED, ticket, {}, automatic=automatic)
    details = {"space_id": str(space_id), "number": ticket.number}
    await record(session, actor, "ticket.created", "ticket", ticket.id, details)
    return ticket
