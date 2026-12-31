"""The tickets of the demo (M4), in the team space: an extra status „Blockiert"
("Blocked"), the epic „Projekt Kranich" ("Project Crane") with two stories, tasks and a
bug in every kind of status, people assigned, tags, the leave page linked, comments in
two ticket threads (after the worker's system entries), and a ticket key mentioned in
the project's channel (its card). The texts: `ticket_texts.py`."""

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

import httpx

from app.demo.api import Locale, WorkerMissing, call, first, mention, post
from app.demo.ticket_texts import TEXTS, TicketTexts

EPIC = TEXTS["de"].epic
FIGURES = TEXTS["de"].figures
TEMPLATE = TEXTS["de"].template


@dataclass
class SeededTickets:
    numbers: dict[str, int] = field(default_factory=dict)  # by title
    tag_ids: dict[str, str] = field(default_factory=dict)  # by name
    status_ids: dict[str, str] = field(default_factory=dict)  # by name


async def statuses(
    admin: httpx.AsyncClient, space_id: str, seeded: SeededTickets, texts: TicketTexts
) -> None:
    """The defaults (renamed in the demo's language), and „Blockiert" (in work, but
    waiting) right after „In Arbeit"."""
    path = f"/api/spaces/{space_id}/ticket-statuses"
    defaults = (await call(admin, "GET", path))["items"]
    for category, name in texts.renames:
        of_category = [s for s in defaults if s["category"] == category]
        status = first(of_category, lambda _s: True, f"status_{category}")
        body = {"name": name, "version": status["version"]}
        status.update(await call(admin, "PATCH", f"/api/ticket-statuses/{status['id']}", body))
    working = first(defaults, lambda s: s["name"] == texts.in_work, "status_in_work")
    body = {"name": texts.blocked, "category": "active", "position": working["position"] + 1}
    await call(admin, "POST", path, body)
    for status in (await call(admin, "GET", path))["items"]:
        seeded.status_ids[status["name"]] = str(status["id"])


async def ticket(
    client: httpx.AsyncClient, space_id: str, seeded: SeededTickets, **body: Any
) -> dict[str, Any]:
    ticket: dict[str, Any] = await call(client, "POST", f"/api/spaces/{space_id}/tickets", body)
    seeded.numbers[ticket["title"]] = int(ticket["number"])
    return ticket


async def move(client: httpx.AsyncClient, ticket: dict[str, Any], status_id: str) -> None:
    body = {"status_id": status_id, "version": ticket["version"]}
    ticket.update(await call(client, "PATCH", f"/api/tickets/{ticket['number']}", body))


async def tag(client: httpx.AsyncClient, ticket: dict[str, Any], *tag_ids: str) -> None:
    body = {"tag_ids": list(tag_ids), "version": ticket["version"]}
    ticket.update(await call(client, "PUT", f"/api/tickets/{ticket['number']}/tags", body))


async def space_tag(client: httpx.AsyncClient, space_id: str, name: str, color: str) -> str:
    body = {"name": name, "color": color, "space_id": space_id}
    return str((await call(client, "POST", "/api/tags", body))["id"])


def _person(ids: dict[str, str], key: str) -> dict[str, str]:
    return {"type": "user", "id": ids[key]}


async def build(
    admin: httpx.AsyncClient,
    people: dict[str, httpx.AsyncClient],
    *,
    space_id: str,
    page_id: str,
    ids: dict[str, str],
    channel_id: str,
    locale: Locale = "de",
) -> SeededTickets:
    """The statuses, tickets, tags, the page link and the card in the channel."""
    texts = TEXTS[locale]
    seeded = SeededTickets()
    anna, ben = people["anna"], people["ben"]
    await statuses(admin, space_id, seeded, texts)
    tags = seeded.tag_ids
    for name, color in ((texts.crane, "#2563eb"), (texts.finance, "#16a34a")):
        tags[name] = await space_tag(anna, space_id, name, color)
    crane, finance = tags[texts.crane], tags[texts.finance]

    epic = await ticket(
        anna,
        space_id,
        seeded,
        title=texts.epic,
        kind="epic",
        priority="high",
        description_md=texts.epic_text,
    )
    await tag(anna, epic, crane)
    kickoff = await ticket(
        anna, space_id, seeded, title=texts.kickoff, kind="story", parent_id=epic["id"]
    )
    forecast = await ticket(
        anna, space_id, seeded, title=texts.forecast, kind="story", parent_id=epic["id"]
    )

    figures = await ticket(
        anna,
        space_id,
        seeded,
        title=texts.figures,
        parent_id=forecast["id"],
        priority="high",
        due_on=(date.today() + timedelta(days=7)).isoformat(),
        assignee=_person(ids, "ben"),
        description_md=texts.figures_text,
    )
    await tag(anna, figures, crane, finance)
    await move(ben, figures, seeded.status_ids[texts.in_work])  # Ben starts on it

    room = await ticket(
        anna,
        space_id,
        seeded,
        title=texts.room,
        parent_id=kickoff["id"],
        assignee=_person(ids, "anna"),
    )
    await move(anna, room, seeded.status_ids[texts.done])
    await ticket(
        anna,
        space_id,
        seeded,
        title=texts.template,
        parent_id=kickoff["id"],
        priority="low",
        assignee=_person(ids, "clara"),
    )
    cost = await ticket(
        anna,
        space_id,
        seeded,
        title=texts.cost,
        parent_id=forecast["id"],
        assignee=_person(ids, "anna"),
    )
    await tag(anna, cost, finance)
    await move(anna, cost, seeded.status_ids[texts.blocked])
    bug = await ticket(
        ben,
        space_id,
        seeded,
        title=texts.bug,
        kind="bug",
        parent_id=epic["id"],
        priority="urgent",
        description_md=texts.bug_text,
    )
    await call(ben, "PUT", f"/api/tickets/{bug['number']}/pages/{page_id}")
    await move(ben, bug, seeded.status_ids[texts.review])
    await ticket(
        ben, space_id, seeded, title=texts.attendees, parent_id=kickoff["id"]
    )  # open, nobody on it yet

    # A ticket key in a channel: readers of the ticket see its card under the message.
    await post(anna, channel_id, texts.card.format(key=figures["key"]))
    return seeded


async def thread_of(client: httpx.AsyncClient, number: int) -> str:
    return str((await call(client, "GET", f"/api/tickets/{number}/thread"))["id"])


async def created_entry(client: httpx.AsyncClient, number: int, *, wait_seconds: float) -> None:
    """Waits until the worker wrote the ticket's first system entry (DemoFailed after
    `wait_seconds`; 0 checks once), so that comments follow it."""
    deadline = time.monotonic() + wait_seconds
    path = f"/api/conversations/{await thread_of(client, number)}/messages"
    while True:
        items = (await call(client, "GET", path))["items"]
        if any(m["kind"] == "system" for m in items):
            return
        if time.monotonic() >= deadline:
            raise WorkerMissing("no system entries in the ticket thread: is the worker running?")
        await asyncio.sleep(0.5)


async def comment(
    people: dict[str, httpx.AsyncClient],
    seeded: SeededTickets,
    ids: dict[str, str],
    *,
    settle: Callable[[], Awaitable[None]],
    wait_seconds: float,
    locale: Locale = "de",
) -> None:
    """Ben asks Anna in the figures' thread, she answers in a reply; Clara comments on
    the template she was given."""
    texts = TEXTS[locale]
    anna, ben, clara = people["anna"], people["ben"], people["clara"]
    await settle()
    for title in (texts.figures, texts.template):
        await created_entry(ben, seeded.numbers[title], wait_seconds=wait_seconds)
    figures = await thread_of(ben, seeded.numbers[texts.figures])
    asked = texts.question.format(mention=mention("Anna Nord", ids["anna"]))
    question = await post(ben, figures, asked, mentions=(ids["anna"],))
    await post(anna, figures, texts.answer, parent_id=question)
    template = await thread_of(clara, seeded.numbers[texts.template])
    await post(clara, template, texts.note)
