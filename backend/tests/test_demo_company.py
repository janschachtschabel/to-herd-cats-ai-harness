"""The demo's company (part `company`, spec 2026-12-30-beispieldaten): a second team with
a space of its own, three more people, a handbook and a project's pages, longer talk,
tickets in every state and appointments; through the public API, in both languages."""

import re
from collections.abc import Awaitable, Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.demo import pages as demo_pages
from app.demo import ticket_texts
from app.demo.api import LOCALES, Locale
from app.demo.build import Seeded, seed
from app.demo.company.calendar import COMPANY
from app.demo.company.pages import NORTH, SERVICE, TEXTS, text_of
from app.demo.company.talk_texts import TALK
from app.demo.company.team import TEXTS as TEAMS
from app.demo.company.ticket_texts import COMMENTS, TICKETS
from app.demo.company.tickets import NORTH as NORTH_TICKETS
from app.demo.company.tickets import SERVICE as SERVICE_TICKETS
from app.demo.company.words import day_in_words
from app.demo.roster import EVERYONE
from app.demo.runner import UI_PARTS
from app.modules.users.models import User
from tests.factories import PASSWORD, login
from tests.test_demo_seed import DEMO_PASSWORD, _get, _handle

KEYS = {spec.key for spec in NORTH + SERVICE}
MARKS = re.compile(r"\{[^{}\\]*\}")


def test_every_page_is_written_in_both_languages() -> None:
    for locale in LOCALES:
        files = {path.stem for path in (TEXTS / locale).glob("*.md")}
        assert files == KEYS | {"handbook"}, locale
        for key in files:
            path = TEXTS / locale / f"{key}.md"
            assert path.read_text(encoding="utf-8").startswith("# "), path
    for key in KEYS - {"faq"}:
        assert text_of("de", key)[1] != text_of("en", key)[1], key


def test_tickets_and_talk_tell_the_same_story_in_both_languages() -> None:
    keys = {spec.key for spec in NORTH_TICKETS + SERVICE_TICKETS}
    assert keys == set(TICKETS["de"]) == set(TICKETS["en"])
    assert [c[:2] for c in COMMENTS["de"]] == [c[:2] for c in COMMENTS["en"]]
    assert set(TALK["de"]) == set(TALK["en"])
    for name, german in TALK["de"].items():
        english = TALK["en"][name]
        assert [(x.by, x.reactions, x.text[:2] == "> ") for x in german] == [
            (x.by, x.reactions, x.text[:2] == "> ") for x in english
        ], name


@pytest.mark.parametrize("locale", LOCALES)
def test_what_was_decided_and_discussed_lies_in_the_past(locale: Locale) -> None:
    """Loaded on any weekday, the week's Monday (`{d-7}`) is the last day surely over."""
    dates = {
        int(days)
        for key in ("decisions", "minutes")
        for days in re.findall(r"\*\*Dat(?:e|um):\*\* \{d([+-]\d+)\}", text_of(locale, key)[1])
    }
    assert dates and max(dates) <= -7


def test_a_day_is_written_as_one_reads_it() -> None:
    day = date(2027, 1, 5)
    assert (day_in_words(day, "de"), day_in_words(day, "en")) == ("05.01.2027", "5 January 2027")


@pytest.mark.parametrize("locale", LOCALES)
def test_no_page_gives_away_the_words_the_search_is_shown_with(locale: Locale) -> None:
    word = demo_pages.TEXTS[locale].word.casefold()
    question = demo_pages.TEXTS[locale].question.casefold()
    for key in KEYS | {"handbook"}:
        text = "\n".join(text_of(locale, key)).casefold()
        assert word not in text and question not in text, key


@pytest.fixture(params=LOCALES)
async def company(
    request: pytest.FixtureRequest,
    session: AsyncSession,
    make_client: Callable[..., Awaitable[AsyncClient]],
    owner_user: User,
) -> tuple[Seeded, dict[str, AsyncClient]]:
    async def connect() -> AsyncClient:
        return await make_client(csrf=True)

    seeded = await seed(
        connect,
        admin_email=owner_user.email,
        admin_password=PASSWORD,
        people_password=DEMO_PASSWORD,
        settle=lambda: _handle(session),
        wait_seconds=0,
        parts=UI_PARTS,
        locale=request.param,
    )
    await _handle(session)
    clients = {}
    for key, email in seeded.emails.items():
        clients[key] = await make_client(csrf=True)
        await login(clients[key], email, DEMO_PASSWORD)
    return seeded, clients


async def _all(client: AsyncClient, path: str, **params: Any) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    cursor: dict[str, str] = {}
    while True:
        page = await _get(client, path, limit=100, **params, **cursor)
        items += page["items"]
        if not page["next_cursor"]:
            return items
        cursor = {"cursor": page["next_cursor"]}


async def test_the_company_as_its_people_find_it(
    company: tuple[Seeded, dict[str, AsyncClient]],
) -> None:
    seeded, people = company
    assert set(seeded.ids) == set(EVERYONE)
    await _spaces_and_teams(seeded, people)
    await _pages(seeded, people)
    await _tickets(seeded, people)
    await _talk(seeded, people)
    await _calendar(seeded, people)


async def _spaces_and_teams(seeded: Seeded, people: dict[str, AsyncClient]) -> None:
    service = TEAMS[seeded.locale].service
    roles = {}
    for key, client in people.items():
        spaces = {s["name"]: s["my_role"] for s in await _all(client, "/api/spaces")}
        roles[key] = spaces.get(service)
        hidden = await client.get(f"/api/spaces/{seeded.service_space_id}")
        assert (hidden.status_code == 404) == (roles[key] is None), key
    assert roles == {
        "anna": "viewer",
        "ben": None,
        "clara": None,
        "david": "moderator",
        "eva": "editor",
        "farid": None,
    }
    clara = await _get(people["clara"], f"/api/spaces/{seeded.space_id}")
    assert clara["my_role"] == "viewer"  # the team gives her no more than she had
    teams = {t["name"]: t for t in (await _get(people["anna"], "/api/teams"))["items"]}
    assert set(teams) == {TEAMS[seeded.locale].service, clara["name"]}


async def _pages(seeded: Seeded, people: dict[str, AsyncClient]) -> None:
    for client, space_id, specs, more in (
        (people["ben"], seeded.space_id, NORTH, 2),  # the handbook and the leave page
        (people["david"], seeded.service_space_id, SERVICE, 0),
    ):
        tree = await _all(client, f"/api/spaces/{space_id}/pages/tree")
        by_title = {p["title"]: p for p in tree}
        assert len(tree) == len(specs) + more
        for spec in specs:
            entry = by_title[text_of(seeded.locale, spec.key)[0]]
            page = await _get(client, f"/api/pages/{entry['id']}")
            assert (page["status"] == "draft", page["no_ai"]) == (spec.draft, spec.no_ai), spec.key
            assert len(page["tags"]) == len(spec.tags), spec.key
            left = [m for m in MARKS.findall(page["content_md"]) if m[1:2] in "d@#"]
            assert left == [], spec.key
            for link in re.findall(r"\[\[([^\]|]+)", page["content_md"]):
                assert link in by_title, (spec.key, link)
        for spec in specs:
            parent = by_title[text_of(seeded.locale, spec.key)[0]]["parent_id"]
            assert (parent is None) == (spec.parent is None), spec.key


async def _tickets(seeded: Seeded, people: dict[str, AsyncClient]) -> None:
    david, texts = people["david"], ticket_texts.TEXTS[seeded.locale]
    service = await _all(david, "/api/tickets", space_id=seeded.service_space_id)
    assert len(service) == len(SERVICE_TICKETS)
    north = {t["title"]: t for t in await _all(david, "/api/tickets", space_id=seeded.space_id)}
    assert {TICKETS[seeded.locale][s.key][0] for s in NORTH_TICKETS} <= set(north)
    shown = {t["status"]["name"] for t in north.values()}
    assert {texts.in_work, texts.blocked, texts.review, texts.done, texts.discarded} <= shown
    plans = north[TICKETS[seeded.locale]["plans"][0]]
    thread = (await _get(david, f"/api/tickets/{plans['number']}/thread"))["id"]
    said = [
        m
        for m in await _all(david, f"/api/conversations/{thread}/messages")
        if m["kind"] == "human"
    ]
    assert [m["reply_count"] for m in said] == [1]


async def _talk(seeded: Seeded, people: dict[str, AsyncClient]) -> None:
    channels = await _all(people["eva"], f"/api/spaces/{seeded.service_space_id}/channels")
    assert len(channels) == 1
    messages = await _all(people["eva"], f"/api/conversations/{channels[0]['id']}/messages")
    texts = "\n".join(m["body_md"] for m in messages)
    assert "HC-" in texts and "{" not in texts
    dms = await _all(people["david"], "/api/dms")
    assert len(dms) == 1


async def _calendar(seeded: Seeded, people: dict[str, AsyncClient]) -> None:
    path = f"/api/spaces/{seeded.service_space_id}/calendars"
    duty = await _all(people["eva"], path)
    assert [c["name"] for c in duty] == [COMPANY[seeded.locale].duty]
    monday = date.fromisoformat(seeded.calendar.week)
    window = {
        "from": f"{monday.isoformat()}T00:00:00Z",
        "to": f"{(monday + timedelta(days=27)).isoformat()}T00:00:00Z",
        "time_zone": "Europe/Berlin",
    }
    events = await _all(people["eva"], "/api/calendar/events", **window)
    titles = [e["title"] for e in events]
    texts = COMPANY[seeded.locale]
    assert (titles.count(texts.eva), titles.count(texts.david)) == (2, 2)  # in turn
    assert {texts.planning, texts.retro, texts.walkthrough, texts.leave, texts.review} <= set(
        titles
    )


def test_the_dialog_names_the_people_the_demo_makes() -> None:
    root = Path(__file__).parents[2] / "frontend/src/features/backup/demo/DemoLoadDialog.tsx"
    named = re.findall(r"\['([^']+)', '([^']+@demo\.example)'\]", root.read_text("utf-8"))
    assert named == [(name, email) for name, email, _role in EVERYONE.values()]
