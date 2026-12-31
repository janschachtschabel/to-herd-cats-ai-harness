"""What the company's people say: longer threads in the demo's channels, a channel for
help with computers, the customer service's channel, a group's direct messages and the
comments below tickets (once the worker wrote their first entries)."""

from collections.abc import Awaitable, Callable, Iterable
from typing import TYPE_CHECKING, Any

import httpx

from app.demo import messaging
from app.demo.api import call, post
from app.demo.company.talk_texts import CHANNELS, TALK, Line
from app.demo.company.ticket_texts import COMMENTS
from app.demo.company.words import Words
from app.demo.tickets import created_entry, thread_of

if TYPE_CHECKING:
    from app.demo.build import Seeded


async def build(
    people: dict[str, httpx.AsyncClient], seeded: "Seeded", service_space: str, words: Words
) -> None:
    own, talk = messaging.TEXTS[words.locale], TALK[words.locale]
    help_channel, service_channel = CHANNELS[words.locale]
    for client, space_id, (name, topic) in (
        (people["anna"], seeded.space_id, help_channel),
        (people["david"], service_space, service_channel),
    ):
        body = {"name": name, "topic": topic}
        channel = await call(client, "POST", f"/api/spaces/{space_id}/channels", body)
        seeded.channels[name] = str(channel["id"])
    group = await call(
        people["ben"], "POST", "/api/dms", {"user_ids": [words.ids["anna"], words.ids["david"]]}
    )
    for conversation, lines in (
        (seeded.channels[own.team], talk["team"]),
        (seeded.channels[own.project], talk["project"]),
        (seeded.channels[help_channel[0]], talk["help"]),
        (seeded.channels[service_channel[0]], talk["service"]),
        (str(group["id"]), talk["group"]),
    ):
        await _say(people, conversation, lines, words)


async def _say(
    people: dict[str, httpx.AsyncClient],
    conversation_id: str,
    lines: Iterable[Line],
    words: Words,
) -> None:
    parent: str | None = None
    for line in lines:
        answers = line.text.startswith("> ")
        text, mentions = words.fill(line.text.removeprefix("> "))
        message = await post(
            people[line.by],
            conversation_id,
            text,
            parent_id=parent if answers else None,
            mentions=mentions,
        )
        if not answers:
            parent = message
        for person, emoji in line.reactions:
            await call(people[person], "PUT", f"/api/messages/{message}/reactions/{emoji}")


async def comment(
    people: dict[str, httpx.AsyncClient],
    tickets: dict[str, dict[str, Any]],
    words: Words,
    *,
    settle: Callable[[], Awaitable[None]],
    wait_seconds: float,
) -> None:
    await settle()
    by_ticket: dict[str, list[Line]] = {}
    for key, person, text in COMMENTS[words.locale]:
        by_ticket.setdefault(key, []).append(Line(person, text))
    for key, lines in by_ticket.items():
        reader, number = people[lines[0].by], int(tickets[key]["number"])
        await created_entry(reader, number, wait_seconds=wait_seconds)
        await _say(people, await thread_of(reader, number), lines, words)
