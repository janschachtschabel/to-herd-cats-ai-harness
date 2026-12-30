"""The company's two teams: „Team Nord“ gets a team of its people, and the customer
service a team with a space of its own, where David moderates, Eva writes and Anna only
reads; Ben, Clara and Farid do not see it."""

from dataclasses import dataclass

import httpx

from app.demo.api import Locale, call
from app.demo.parts import SPACE


@dataclass(frozen=True)
class TeamTexts:
    north: str  # what the team does
    service: str  # the second team's name, and its space's
    service_does: str


TEXTS: dict[Locale, TeamTexts] = {
    "de": TeamTexts(
        north="Projekte bei Kunden, vom Angebot bis zur Einführung",
        service="Kundenservice",
        service_does="Fragen, Störungen und Wünsche unserer Kundinnen und Kunden",
    ),
    "en": TeamTexts(
        north="Projects at customers', from the offer to the roll-out",
        service="Customer Service",
        service_does="Our customers' questions, faults and wishes",
    ),
}


async def build(
    admin: httpx.AsyncClient, *, space_id: str, ids: dict[str, str], locale: Locale
) -> str:
    """Makes both teams; returns the customer service's space."""
    texts = TEXTS[locale]
    north = {
        "name": SPACE[locale],
        "description": texts.north,
        "member_ids": [ids[key] for key in ("anna", "ben", "clara", "farid")],
        "space_id": space_id,
        "role": "viewer",  # everyone keeps the role of their own in the space
    }
    await call(admin, "POST", "/api/teams", north)
    service = {
        "name": texts.service,
        "description": texts.service_does,
        "member_ids": [ids["david"], ids["eva"]],
        "role": "editor",
    }
    made = await call(admin, "POST", "/api/teams", service)
    service_space = str(made["space"]["id"])
    for key, role in (("david", "moderator"), ("anna", "viewer")):
        member = {"member_type": "user", "member_id": ids[key], "role": role}
        await call(admin, "PUT", f"/api/spaces/{service_space}/members", member)
    return service_space
