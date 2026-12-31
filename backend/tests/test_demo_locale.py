"""The demo in English (plan zweisprachige Doku Task 6, decision 8): `seed(...,
locale="en")` writes every text in English („Team North“, „Handbook“, „Leave“,
#team-north) and makes the people English speakers, their names unchanged; German
stays the default; the administration's load builds in the loading owner's language."""

from collections.abc import Awaitable, Callable
from dataclasses import fields
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo import (
    ai_texts,
    automations,
    boards,
    calendar,
    mail,
    mcp,
    messaging,
    pages,
    sprints,
    ticket_texts,
)
from app.demo.api import LOCALES, locale_of
from app.demo.build import ALL_PARTS, SPACE, seed
from app.demo.roster import PEOPLE
from app.modules.users.models import User
from scripts.demo_seed import main
from tests.factories import CSRF, PASSWORD, login
from tests.factories_demo import PEOPLE_PASSWORD, DemoBench, demo_bench, worker
from tests.test_demo_seed import DEMO_PASSWORD, _get, _handle

__all__ = ["demo_bench", "worker"]

TABLES = (
    pages.TEXTS,
    messaging.TEXTS,
    ticket_texts.TEXTS,
    sprints.TEXTS,
    boards.TEXTS,
    calendar.TEXTS,
    ai_texts.TEXTS,
    automations.TEXTS,
    mail.TEXTS,
    mcp.TEXTS,
)


@pytest.mark.parametrize("table", TABLES)
def test_every_text_table_has_both_languages_and_they_differ(table: dict[Any, Any]) -> None:
    assert set(table) == set(LOCALES)
    german, english = table["de"], table["en"]
    for field in fields(german):
        if field.name != "renames":  # the database's defaults are German already
            assert getattr(german, field.name) != getattr(english, field.name), field.name


def test_an_unknown_locale_is_german() -> None:
    assert (locale_of("en"), locale_of("de"), locale_of(None), locale_of("fr")) == (
        "en",
        "de",
        "de",
        "de",
    )


def test_the_command_takes_only_known_locales() -> None:
    with pytest.raises(SystemExit) as refused:
        main(["--admin", "a@example.com", "--locale", "fr"])
    assert refused.value.code == 2


@pytest.fixture
async def english(
    session: AsyncSession,
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
) -> dict[str, Any]:
    async def connect() -> AsyncClient:
        return await make_client(csrf=True)

    seeded = await seed(
        connect,
        admin_email=owner_user.email,
        admin_password=PASSWORD,
        people_password=DEMO_PASSWORD,
        settle=lambda: _handle(session),
        wait_seconds=0,
        parts=ALL_PARTS - {"company"},  # the company has tests of its own
        locale="en",
    )
    await _handle(session)
    anna = await make_client(csrf=True)
    await login(anna, seeded.emails["anna"], DEMO_PASSWORD)
    return {"seeded": seeded, "anna": anna}


async def test_the_english_build_names_space_pages_channels_and_tickets_in_english(
    english: dict[str, Any],
) -> None:
    seeded, anna = english["seeded"], english["anna"]
    space = await _get(anna, f"/api/spaces/{seeded.space_id}")
    assert space["name"] == "Team North" == SPACE["en"]
    tree = await _get(anna, f"/api/spaces/{seeded.space_id}/pages/tree", limit=100)
    titles = {p["title"] for p in tree["items"] if not p["path"].startswith("_")}
    assert titles == {"Handbook", "Leave"}
    channels = await _get(anna, f"/api/spaces/{seeded.space_id}/channels")
    assert [c["name"] for c in channels["items"]] == ["project-crane", "team-north"]
    assert set(seeded.channels) == {"project-crane", "team-north"}

    statuses = await _get(anna, f"/api/spaces/{seeded.space_id}/ticket-statuses")
    names = [s["name"] for s in statuses["items"]]
    assert names == ["New", "In progress", "Blocked", "In review", "Done", "Discarded"]
    assert "Project Crane" in seeded.tickets.numbers
    assert "Collect the figures for the first quarter" in seeded.tickets.numbers
    assert len(seeded.tickets.numbers) == 11 and len(seeded.sprints) == 3

    calendars = await _get(anna, "/api/calendars", limit=100)
    assert "Team North" in {c["name"] for c in calendars["items"]}
    me = await _get(anna, "/api/auth/me")
    assert (me["user"]["name"], me["user"]["locale"]) == (PEOPLE["anna"][0], "en")
    assert me["user"]["position"] == "Head of Team North"
    assert "plan the sprints" in me["user"]["introduction"]


async def test_the_german_build_stays_the_default(
    session: AsyncSession,
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
) -> None:
    async def connect() -> AsyncClient:
        return await make_client(csrf=True)

    seeded = await seed(
        connect,
        admin_email=owner_user.email,
        admin_password=PASSWORD,
        people_password=DEMO_PASSWORD,
        settle=lambda: _handle(session),
        wait_seconds=0,
        parts=frozenset({"pages", "messaging"}),
    )
    assert seeded.locale == "de"
    assert set(seeded.channels) == {"projekt-kranich", "team-nord"}
    ben = await make_client(csrf=True)
    await login(ben, seeded.emails["ben"], DEMO_PASSWORD)
    assert (await _get(ben, "/api/auth/me"))["user"]["locale"] == "de"
    assert (await _get(ben, f"/api/spaces/{seeded.space_id}"))["name"] == "Team Nord"


async def test_the_load_builds_in_the_owners_language(demo_bench: DemoBench, worker: None) -> None:
    bench = demo_bench
    me = (await bench.owner.get("/api/auth/me")).json()
    body = {"locale": "en", "version": me["user"]["version"]}
    changed = await bench.owner.patch("/api/auth/me", json=body, headers=CSRF)
    assert changed.status_code == 200, changed.text

    assert (await bench.load()).status_code == 202
    load = await bench.wait()
    assert load["state"] == "done", load

    spaces = (await bench.owner.get("/api/spaces?limit=100")).json()["items"]
    teams = {s["name"]: s for s in spaces if s["kind"] == "team"}
    assert set(teams) == {"Team North", "Customer Service"}
    team = teams["Team North"]
    channels = (await bench.owner.get(f"/api/spaces/{team['id']}/channels")).json()["items"]
    assert sorted(c["name"] for c in channels) == ["it-help", "project-crane", "team-north"]
    anna = await bench.make()
    await login(anna, PEOPLE["anna"][1], PEOPLE_PASSWORD)
    assert (await anna.get("/api/auth/me")).json()["user"]["locale"] == "en"
    tree = (await anna.get(f"/api/spaces/{team['id']}/pages/tree?limit=100")).json()["items"]
    assert {"Handbook", "Leave", "Project Crane"} <= {p["title"] for p in tree}


async def test_the_load_builds_in_the_language_chosen(demo_bench: DemoBench, worker: None) -> None:
    bench = demo_bench
    refused = await bench.load(language="fr")
    assert refused.status_code == 422, refused.text
    assert refused.json()["error"]["code"] == "validation_failed"
    # The owner's profile speaks German; the choice in the dialog wins.
    assert (await bench.owner.get("/api/auth/me")).json()["user"]["locale"] != "en"
    assert (await bench.load(language="en")).status_code == 202
    load = await bench.wait()
    assert load["state"] == "done", load
    spaces = (await bench.owner.get("/api/spaces?limit=100")).json()["items"]
    assert {s["name"] for s in spaces if s["kind"] == "team"} == {"Team North", "Customer Service"}
