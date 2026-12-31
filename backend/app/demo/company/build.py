"""Builds the part `company` in order: teams, pages, tickets, talk, appointments."""

from collections.abc import Awaitable, Callable
from datetime import date
from typing import TYPE_CHECKING

import httpx

from app.demo import ticket_texts
from app.demo.api import Locale
from app.demo.company import calendar, pages, talk, team, tickets
from app.demo.company.words import Words
from app.demo.tickets import space_tag

if TYPE_CHECKING:
    from app.demo.build import Seeded

# Tags of the company's own, by our key: name and tone. The first two are Team Nord's,
# the others the customer service's.
TAGS: dict[Locale, dict[str, tuple[str, str]]] = {
    "de": {
        "team": ("handbuch", "#7c3aed"),
        "rule": ("regel", "#0891b2"),
        "fault": ("störung", "#dc2626"),
        "wish": ("wunsch", "#ca8a04"),
    },
    "en": {
        "team": ("handbook", "#7c3aed"),
        "rule": ("rule", "#0891b2"),
        "fault": ("fault", "#dc2626"),
        "wish": ("wish", "#ca8a04"),
    },
}


async def build(
    admin: httpx.AsyncClient,
    people: dict[str, httpx.AsyncClient],
    seeded: "Seeded",
    *,
    settle: Callable[[], Awaitable[None]],
    wait_seconds: float,
) -> str:
    """The customer service's space."""
    locale = seeded.locale
    monday = date.fromisoformat(seeded.calendar.week)
    words = Words(locale, monday, seeded.ids)
    service_space = await team.build(admin, space_id=seeded.space_id, ids=seeded.ids, locale=locale)
    texts, made = ticket_texts.TEXTS[locale], {"handbook": seeded.handbook_id}
    own = seeded.tickets.tag_ids
    tags = {"crane": own[texts.crane], "finance": own[texts.finance]}
    for key, (name, tone) in TAGS[locale].items():
        north = key in ("team", "rule")
        client, space_id = (
            (people["anna"], seeded.space_id) if north else (people["david"], service_space)
        )
        tags[key] = await space_tag(client, space_id, name, tone)

    await pages.build(people, seeded.space_id, pages.NORTH, words, tags=tags, made=made)
    await pages.build(people, service_space, pages.SERVICE, words, tags=tags, made=made)
    await pages.extend_handbook(people["anna"], seeded.handbook_id, words)
    await pages.attach_budget(people["ben"], made["charter"], locale)

    board = await tickets.north(people, seeded, words, tags=tags, pages=made)
    board |= await tickets.service(admin, people, service_space, words, tags=tags, pages=made)
    await talk.build(people, seeded, service_space, words)
    await talk.comment(people, board, words, settle=settle, wait_seconds=wait_seconds)
    await calendar.build(
        people,
        calendar_id=seeded.calendar.calendar_id,
        service_space=service_space,
        monday=monday,
        ids=seeded.ids,
        locale=locale,
    )
    return service_space
