"""The company's tickets: more work on „Projekt Kranich“ and a second epic in „Team
Nord“, and the customer service's own board, each ticket where its story stands."""

from dataclasses import dataclass
from datetime import timedelta
from typing import TYPE_CHECKING, Any

import httpx

from app.demo import ticket_texts, tickets
from app.demo.api import call
from app.demo.company.ticket_texts import TICKETS
from app.demo.company.words import Words
from app.demo.tickets import SeededTickets

if TYPE_CHECKING:
    from app.demo.build import Seeded


@dataclass(frozen=True)
class TicketSpec:
    key: str
    by: str
    kind: str = "task"
    parent: str | None = None
    assignee: str | None = None
    status: str | None = None  # a field of the demo's ticket texts, or `cancelled`
    sprint: str | None = None
    priority: str = "normal"
    due: int | None = None  # days from the Monday of `Words`
    tags: tuple[str, ...] = ()
    page: str | None = None


NOW, NEXT = "Sprint 46", "Sprint 47"
NORTH = (
    TicketSpec("handbook", "anna", "epic", tags=("team",)),
    TicketSpec("week", "anna", "story", "handbook", "anna", "done", NOW, page="week"),
    TicketSpec("rules", "eva", "story", "handbook", "eva", "review", NOW, page="security"),
    TicketSpec("outdated", "farid", "story", "handbook", "farid", sprint=NEXT, priority="low"),
    TicketSpec(
        "plans", "ben", "task", "epic", "farid", "in_work", NOW, "high", 3, ("crane",), "risks"
    ),
    TicketSpec("import", "ben", "task", "epic", "ben", "in_work", NOW, due=4, tags=("crane",)),
    TicketSpec(
        "privacy", "eva", "task", "epic", "eva", "review", NOW, "high", 2, ("crane",), "risks"
    ),
    TicketSpec("phones", "ben", "task", "epic", "ben", "blocked", NOW, tags=("crane", "finance")),
    TicketSpec("access", "ben", "task", "epic", "eva", "done", NOW, tags=("crane",)),
    TicketSpec("training", "ben", "story", "epic", "ben", sprint=NEXT, due=11, tags=("crane",)),
    TicketSpec("night", "farid", "bug", "epic", None, None, NOW, "high", tags=("crane",)),
    TicketSpec("app", "ben", "story", "epic", status="cancelled", priority="low"),
)
SERVICE = (
    TicketSpec("login", "david", "bug", None, "eva", "review", None, "urgent", None, ("fault",)),
    TicketSpec("report", "david", "bug", None, "eva", "in_work", None, due=2, tags=("fault",)),
    TicketSpec("double", "david", "bug", None, "david", "done", tags=("fault",), page="faq"),
    TicketSpec("faq", "david", "task", None, "eva", "review", None, "low", page="faq"),
    TicketSpec("export", "david", "story", None, "david", tags=("wish",)),
    TicketSpec("print", "eva", "story", priority="low", tags=("wish",)),
)


async def north(
    people: dict[str, httpx.AsyncClient],
    seeded: "Seeded",
    words: Words,
    *,
    tags: dict[str, str],
    pages: dict[str, str],
) -> dict[str, dict[str, Any]]:
    """The tickets of „Team Nord“, in the sprints that run and come."""
    epic = seeded.tickets.numbers[ticket_texts.TEXTS[words.locale].epic]
    made = {"epic": await call(people["anna"], "GET", f"/api/tickets/{epic}")}
    for spec in NORTH:
        await _make(people, seeded.space_id, seeded.tickets, spec, words, made, tags, pages, "anna")
        if spec.sprint is not None:  # planning is the moderator's
            body = {
                "sprint_id": seeded.sprints[spec.sprint],
                "version": made[spec.key]["version"],
            }
            path = f"/api/tickets/{made[spec.key]['number']}"
            made[spec.key] = await call(people["anna"], "PATCH", path, body)
        await _advance(people, seeded.tickets, spec, words, made, "anna")
    return made


async def service(
    admin: httpx.AsyncClient,
    people: dict[str, httpx.AsyncClient],
    space_id: str,
    words: Words,
    *,
    tags: dict[str, str],
    pages: dict[str, str],
) -> dict[str, dict[str, Any]]:
    """The customer service's board, with the same statuses."""
    board = SeededTickets()
    await tickets.statuses(admin, space_id, board, ticket_texts.TEXTS[words.locale])
    made: dict[str, dict[str, Any]] = {}
    for spec in SERVICE:
        await _make(people, space_id, board, spec, words, made, tags, pages, "david")
        await _advance(people, board, spec, words, made, "david")
    return made


async def _make(
    people: dict[str, httpx.AsyncClient],
    space_id: str,
    board: SeededTickets,
    spec: TicketSpec,
    words: Words,
    made: dict[str, dict[str, Any]],
    tags: dict[str, str],
    pages: dict[str, str],
    lead: str,
) -> None:
    title, text = TICKETS[words.locale][spec.key]
    client = people[spec.by]
    body: dict[str, Any] = {
        "title": title,
        "description_md": text,
        "kind": spec.kind,
        "priority": spec.priority,
    }
    if spec.parent is not None:
        body["parent_id"] = made[spec.parent]["id"]
    if spec.due is not None:
        body["due_on"] = (words.monday + timedelta(days=spec.due)).isoformat()
    ticket = await tickets.ticket(client, space_id, board, **body)
    if spec.tags:
        await tickets.tag(client, ticket, *(tags[name] for name in spec.tags))
    if spec.page is not None:
        await call(client, "PUT", f"/api/tickets/{ticket['number']}/pages/{pages[spec.page]}")
    if spec.assignee is not None:
        # One takes one's own work; whoever moderates the space gives out the rest.
        gives = client if spec.assignee == spec.by else people[lead]
        change = {
            "assignee": {"type": "user", "id": words.ids[spec.assignee]},
            "version": ticket["version"],
        }
        ticket.update(await call(gives, "PATCH", f"/api/tickets/{ticket['number']}", change))
    made[spec.key] = ticket
    words.tickets[spec.key] = str(ticket["key"])


async def _advance(
    people: dict[str, httpx.AsyncClient],
    board: SeededTickets,
    spec: TicketSpec,
    words: Words,
    made: dict[str, dict[str, Any]],
    lead: str,
) -> None:
    if spec.status is None:
        return
    texts = ticket_texts.TEXTS[words.locale]
    name = texts.discarded if spec.status == "cancelled" else getattr(texts, spec.status)
    mover = people[spec.assignee or lead]
    await tickets.move(mover, made[spec.key], board.status_ids[name])
