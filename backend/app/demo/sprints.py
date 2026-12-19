"""The sprints of the demo (M4b), in the team space: „Sprint 45" ran three weeks ago and is
closed (its unfinished tickets went on into the next sprint, its tally kept),
„Sprint 46" runs now and fills the daily view, „Sprint 47" is planned; two new tasks
and the epic with its stories stay in the backlog. Anna (moderator) plans the sprints
and puts the tickets in, through the public API."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import httpx

from app.demo import ticket_texts
from app.demo.api import Locale, call
from app.demo.tickets import SeededTickets


@dataclass(frozen=True)
class SprintTexts:
    backlog: tuple[str, str]  # two tasks of the kick-off story no sprint holds
    goals: tuple[str, str, str]  # of Sprint 45, 46 and 47


TEXTS: dict[Locale, SprintTexts] = {
    "de": SprintTexts(
        backlog=("Feedbackrunde nach dem Kick-off planen", "Folien für den Kick-off"),
        goals=(
            "Kick-off organisiert, Zahlen angefragt",
            "Prognose steht, Fehler im Urlaubsrechner behoben",
            "Kick-off durchführen",
        ),
    ),
    "en": SprintTexts(
        backlog=("Plan a feedback round after the kick-off", "Slides for the kick-off"),
        goals=(
            "Kick-off organised, figures requested",
            "Forecast done, leave calculator bug fixed",
            "Hold the kick-off",
        ),
    ),
}
KICKOFF = ticket_texts.TEXTS["de"].kickoff
BACKLOG = TEXTS["de"].backlog


def sprints(locale: Locale) -> tuple[tuple[str, str, int, tuple[str, ...]], ...]:
    """Name, goal, first day (days from today) and the tickets put in while planned;
    two weeks each."""
    goals, tickets = TEXTS[locale].goals, ticket_texts.TEXTS[locale]
    return (
        ("Sprint 45", goals[0], -21, (tickets.room, tickets.cost, tickets.figures)),
        ("Sprint 46", goals[1], -7, (tickets.bug, tickets.template)),
        ("Sprint 47", goals[2], 7, (tickets.attendees,)),
    )


SPRINTS = sprints("de")


async def _into(
    client: httpx.AsyncClient, seeded: SeededTickets, title: str, sprint_id: str
) -> None:
    number = seeded.numbers[title]
    ticket = await call(client, "GET", f"/api/tickets/{number}")
    body = {"sprint_id": sprint_id, "version": ticket["version"]}
    await call(client, "PATCH", f"/api/tickets/{number}", body)


async def _backlog(
    client: httpx.AsyncClient, space_id: str, seeded: SeededTickets, locale: Locale
) -> None:
    """Two tasks of the kick-off story that no sprint holds yet."""
    path = f"/api/spaces/{space_id}/tickets"
    kickoff_title = ticket_texts.TEXTS[locale].kickoff
    kickoff = await call(client, "GET", f"/api/tickets/{seeded.numbers[kickoff_title]}")
    for title in TEXTS[locale].backlog:
        ticket = await call(client, "POST", path, {"title": title, "parent_id": kickoff["id"]})
        seeded.numbers[title] = int(ticket["number"])


async def build(
    people: dict[str, httpx.AsyncClient],
    *,
    space_id: str,
    seeded: SeededTickets,
    locale: Locale = "de",
) -> dict[str, str]:
    """Plans the three sprints, fills them, runs and closes the first (unfinished into
    the next), starts the second. Returns the sprint ids by name."""
    anna = people["anna"]
    await _backlog(anna, space_id, seeded, locale)
    today = date.today()
    made: dict[str, dict[str, Any]] = {}
    for name, goal, offset, titles in sprints(locale):
        body = {
            "name": name,
            "goal": goal,
            "starts_on": (today + timedelta(days=offset)).isoformat(),
            "ends_on": (today + timedelta(days=offset + 13)).isoformat(),
        }
        sprint = await call(anna, "POST", f"/api/spaces/{space_id}/sprints", body)
        made[name] = sprint
        for title in titles:
            await _into(anna, seeded, title, str(sprint["id"]))

    first = made["Sprint 45"]
    started = await call(
        anna, "POST", f"/api/sprints/{first['id']}/start", {"version": first["version"]}
    )
    close = {"version": started["version"], "move_open_to": "next"}  # next: Sprint 46
    await call(anna, "POST", f"/api/sprints/{first['id']}/close", close)
    planned = await call(anna, "GET", f"/api/spaces/{space_id}/sprints?state=planned")
    nearest = planned["items"][0]  # earliest first: Sprint 46, read again after the close
    await call(anna, "POST", f"/api/sprints/{nearest['id']}/start", {"version": nearest["version"]})
    return {name: str(sprint["id"]) for name, sprint in made.items()}
