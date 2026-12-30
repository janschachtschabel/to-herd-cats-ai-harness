"""The demo's messages (M3), through the public API as the browser sends them: two
channels in the team space with messages, mentions, reactions and a thread, a direct
message between Anna and Ben, and the page discussion of the leave page, which starts
once the worker has written the page's system entries."""

import asyncio
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING

import httpx

from app.demo.api import Locale, WorkerMissing, call, mention, post

if TYPE_CHECKING:
    from app.demo.build import Seeded

SYSTEM_ENTRIES = 3  # page.created, page.published, page.version_restored


@dataclass(frozen=True)
class MessageTexts:
    team: str  # the team's channel (`Seeded.channels` is keyed by these names)
    team_topic: str
    project: str  # the project's channel
    welcome: str
    thanks: str  # {mention}
    kickoff: str  # {mention}
    will_do: str
    reading: str
    dm_ask: str
    dm_answer: str
    question: str  # {mention}
    answer: str


TEXTS: dict[Locale, MessageTexts] = {
    "de": MessageTexts(
        team="team-nord",
        team_topic="Alles rund ums Team",
        project="projekt-kranich",
        welcome="Willkommen im Kanal von **Team Nord**. Hier besprechen wir alles rund ums Team.",
        thanks="Danke! {mention}, das Handbuch hat jetzt eine Urlaubsseite.",
        kickoff="Kick-off am Mittwoch um 14 Uhr. {mention}, bringst du die Zahlen mit?",
        will_do="Mache ich, inklusive Prognose.",
        reading="Ich lese mit und schreibe Protokoll.",
        dm_ask="Hast du kurz Zeit wegen des Budgets?",
        dm_answer="Klar, ruf einfach an.",
        question="{mention}, gilt die Regel auch für Teilzeit?",
        answer="Ja, anteilig nach Arbeitstagen.",
    ),
    "en": MessageTexts(
        team="team-north",
        team_topic="All about the team",
        project="project-crane",
        welcome=(
            "Welcome to the **Team North** channel. "
            "This is where we talk about anything team related."
        ),
        thanks="Thanks! {mention}, the handbook has a leave page now.",
        kickoff="Kick-off on Wednesday at 2pm. {mention}, can you bring the figures?",
        will_do="Will do, forecast included.",
        reading="I'm following along and taking the minutes.",
        dm_ask="Do you have a minute about the budget?",
        dm_answer="Sure, just give me a call.",
        question="{mention}, does the rule apply to part-time too?",
        answer="Yes, pro rata by working days.",
    ),
}


async def channels(
    people: dict[str, httpx.AsyncClient], seeded: "Seeded", *, locale: Locale = "de"
) -> None:
    texts = TEXTS[locale]
    anna, ben, clara = people["anna"], people["ben"], people["clara"]
    channels = f"/api/spaces/{seeded.space_id}/channels"
    for name, topic in ((texts.team, texts.team_topic), (texts.project, None)):
        channel = await call(anna, "POST", channels, {"name": name, "topic": topic})
        seeded.channels[name] = str(channel["id"])

    team = seeded.channels[texts.team]
    welcome = await post(anna, team, texts.welcome)
    clara_id = seeded.ids["clara"]
    thanks = texts.thanks.format(mention=mention("Clara Klein", clara_id))
    await post(ben, team, thanks, mentions=(clara_id,))
    for client, emoji in ((clara, "👍"), (ben, "🎉")):
        await call(client, "PUT", f"/api/messages/{welcome}/reactions/{emoji}")

    project, ben_id = seeded.channels[texts.project], seeded.ids["ben"]
    asked = texts.kickoff.format(mention=mention("Ben Berg", ben_id))
    kickoff = await post(anna, project, asked, mentions=(ben_id,))
    await post(ben, project, texts.will_do, parent_id=kickoff)
    await post(clara, project, texts.reading, parent_id=kickoff)


async def direct_message(
    people: dict[str, httpx.AsyncClient], seeded: "Seeded", *, locale: Locale = "de"
) -> None:
    texts = TEXTS[locale]
    dm = await call(people["anna"], "POST", "/api/dms", {"user_ids": [seeded.ids["ben"]]})
    seeded.dm_id = str(dm["id"])
    await post(people["anna"], seeded.dm_id, texts.dm_ask)
    await post(people["ben"], seeded.dm_id, texts.dm_answer)


async def timeline_ready(
    client: httpx.AsyncClient, conversation_id: str, *, wait_seconds: float
) -> None:
    """Waits until the worker wrote the page's system entries (DemoFailed after
    `wait_seconds`; 0 checks once)."""
    deadline = time.monotonic() + wait_seconds
    path = f"/api/conversations/{conversation_id}/messages"
    while True:
        items = (await call(client, "GET", path))["items"]
        if sum(1 for m in items if m["kind"] == "system") >= SYSTEM_ENTRIES:
            return
        if time.monotonic() >= deadline:
            raise WorkerMissing("no system entries in the page discussion: is the worker running?")
        await asyncio.sleep(0.5)


async def discussion(
    people: dict[str, httpx.AsyncClient],
    seeded: "Seeded",
    wait_seconds: float,
    *,
    locale: Locale = "de",
) -> None:
    ben, anna = people["ben"], people["anna"]
    thread = await call(ben, "GET", f"/api/pages/{seeded.page_id}/thread")
    await timeline_ready(ben, str(thread["id"]), wait_seconds=wait_seconds)
    anna_id = seeded.ids["anna"]
    texts = TEXTS[locale]
    asked = texts.question.format(mention=mention("Anna Nord", anna_id))
    question = await post(ben, str(thread["id"]), asked, mentions=(anna_id,))
    await post(anna, str(thread["id"]), texts.answer, parent_id=question)
