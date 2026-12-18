"""Agents at work in the demo (M6), in the team space (texts: `ai_texts.py`), through
the public API: the connection "Demo-Modell" with the standard assignment (Clara has no
AI), two agents (Hilda, level 1, viewer; Otto, level 2, editor, with the space's skill „protokoll"),
Ben's conversation with Hilda and her answer, a ticket Anna assigns to Otto that he
works up to „Zur Prüfung", Otto's open proposal for „Handbuch", his memory page
(asked in the thread of „Handbuch"), and a pending approval for Ben.

How the demo gets a model (`Ai`, `from_env`): `ai_model.py`."""

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.demo.ai_model import Ai, from_env
from app.demo.ai_texts import TEXTS, AiTexts
from app.demo.api import DemoFailed, Locale, call, first, post
from app.demo.idle_agents import INSTRUCTIONS, INTROS

__all__ = ["Ai", "DemoFailed", "SeededAi", "build", "from_env"]

Clients = dict[str, httpx.AsyncClient]
_DE = TEXTS["de"]
SKILL = _DE.skill
TICKET = _DE.ticket
LEAVE_ANSWER = _DE.leave_answer
TICKET_ANSWER = _DE.ticket_answer
MEMORY = _DE.memory
HANDBOOK_PROPOSAL = _DE.handbook_proposal
LEAVE_PROPOSAL = _DE.leave_proposal


@dataclass
class SeededAi:
    connection_id: str = ""
    agents: dict[str, str] = field(default_factory=dict)  # ids: hilda, otto
    skill_id: str = ""
    dms: dict[str, str] = field(default_factory=dict)  # ben_hilda, anna_otto, ben_otto
    ticket_number: int = 0
    runs: dict[str, str] = field(default_factory=dict)  # by step
    approval_id: str | None = None
    memory_page_id: str | None = None


def _calls(*calls: tuple[str, dict[str, Any]]) -> dict[str, Any]:
    return {"tool_calls": [{"name": name, "arguments": args} for name, args in calls]}


async def _setup(
    admin: httpx.AsyncClient, ai: Ai, ids: dict[str, str], space_id: str, locale: Locale
) -> SeededAi:
    texts, (hilda_intro, otto_intro) = TEXTS[locale], INTROS[locale]
    made = SeededAi()
    body = ai.connection_body(texts.connection)
    connection = await call(admin, "POST", "/api/ai/connections", body)
    made.connection_id = str(connection["id"])
    version = (await call(admin, "GET", "/api/ai/assignments"))["version"]
    target = {"connection_id": made.connection_id, "model": ai.model}
    await call(admin, "PUT", "/api/ai/assignments/default", {"target": target, "version": version})
    no_ai = {"no_ai": True, "version": None}
    await call(admin, "PUT", f"/api/ai/assignments/users/{ids['clara']}", no_ai)
    for key, name, level, role, intro in (
        ("hilda", "Hilda", 1, "viewer", hilda_intro),
        ("otto", "Otto", 2, "editor", otto_intro),
    ):
        agent = await call(
            admin,
            "POST",
            "/api/agents",
            {
                "name": name,
                "intro": intro,
                "instructions": INSTRUCTIONS[locale],
                "connection_id": made.connection_id,
                "model": ai.model,
                "responsible_user_id": ids["anna"],
                "status": "active",
                "level": level,
            },
        )
        made.agents[key] = str(agent["id"])
        member = {"member_type": "agent", "member_id": made.agents[key], "role": role}
        await call(admin, "PUT", f"/api/spaces/{space_id}/members", member)
    skill = await call(
        admin,
        "POST",
        "/api/skills",
        {
            "space_id": space_id,
            "name": texts.skill_name,
            "description": texts.skill_description,
            "content": texts.skill,
        },
    )
    made.skill_id = str(skill["id"])
    otto = await call(admin, "GET", f"/api/agents/{made.agents['otto']}")
    body = {"skill_ids": [made.skill_id], "version": otto["version"]}
    await call(admin, "PUT", f"/api/agents/{made.agents['otto']}/skills", body)
    return made


async def _newest(client: httpx.AsyncClient, agent_id: str) -> dict[str, Any] | None:
    runs = await call(client, "GET", f"/api/runs?agent_id={agent_id}&limit=1")
    return runs["items"][0] if runs["items"] else None


async def _step(
    client: httpx.AsyncClient,
    agent_id: str,
    ai: Ai,
    replies: list[dict[str, Any]],
    start: Callable[[], Awaitable[object]],
    wait_seconds: float,
) -> dict[str, Any]:
    """Scripts the stub (if any), starts a run with `start()` and waits until it has
    ended or waits for someone (DemoFailed after `wait_seconds`; 0 checks once)."""
    before = await _newest(client, agent_id)
    if ai.script is not None:
        await ai.script(replies)
    await start()
    deadline = time.monotonic() + wait_seconds
    while True:
        await ai.work()
        run = await _newest(client, agent_id)
        fresh = run is not None and (before is None or run["id"] != before["id"])
        if run is not None and fresh and run["state"] in ("done", "waiting"):
            return run
        if time.monotonic() >= deadline:
            raise DemoFailed("an agent's run did not end: is the worker running?")
        await asyncio.sleep(0.5)


async def _dm(client: httpx.AsyncClient, agent_id: str) -> str:
    return str((await call(client, "POST", "/api/dms", {"agent_id": agent_id}))["id"])


async def build(
    admin: httpx.AsyncClient,
    people: Clients,
    *,
    ai: Ai,
    ids: dict[str, str],
    space_id: str,
    handbook_id: str,
    leave_id: str,
    wait_seconds: float = 60,
    locale: Locale = "de",
) -> SeededAi:
    texts = TEXTS[locale]
    made = await _setup(admin, ai, ids, space_id, locale)
    hilda, otto = made.agents["hilda"], made.agents["otto"]
    anna, ben = people["anna"], people["ben"]
    made.dms = {
        "ben_hilda": await _dm(ben, hilda),
        "anna_otto": await _dm(anna, otto),
        "ben_otto": await _dm(ben, otto),
    }

    def ask(client: httpx.AsyncClient, dm: str, text: str) -> Callable[[], Awaitable[str]]:
        return lambda: post(client, made.dms[dm], text)

    replies = [_calls(("read_page", {"page_id": leave_id})), {"content": texts.leave_answer}]
    start = ask(ben, "ben_hilda", texts.ask_leave)
    made.runs["answer"] = (await _step(ben, hilda, ai, replies, start, wait_seconds))["id"]

    made.runs["ticket"] = await _ticket(anna, made, ai, space_id, wait_seconds, texts)

    change = {
        "page_id": handbook_id,
        "content_md": texts.handbook_proposal,
        "reason": texts.template_reason,
    }
    replies = [_calls(("propose_page_change", change)), {"content": texts.proposed}]
    start = ask(anna, "anna_otto", texts.ask_template)
    made.runs["proposal"] = (await _step(anna, otto, ai, replies, start, wait_seconds))["id"]

    memory = {"space_id": space_id, "content": texts.memory}  # asked where the team reads
    replies = [_calls(("update_memory", memory)), {"content": texts.remembered}]
    thread = str((await call(anna, "GET", f"/api/pages/{handbook_id}/thread"))["id"])
    start = lambda: post(anna, thread, texts.remember, mentions=(otto,))  # noqa: E731
    made.runs["memory"] = (await _step(anna, otto, ai, replies, start, wait_seconds))["id"]
    made.memory_page_id = await _memory_page(anna, space_id)

    await _confirm(admin, otto, "propose_page_change")
    change = {
        "page_id": leave_id,
        "content_md": texts.leave_proposal,
        "reason": texts.expiry_reason,
    }
    start = ask(ben, "ben_otto", texts.ask_expiry)
    replies = [_calls(("propose_page_change", change))]
    run = await _step(ben, otto, ai, replies, start, wait_seconds)
    made.runs["approval"] = str(run["id"])
    pending = await call(ben, "GET", "/api/approvals?state=pending&limit=100")
    found = [a for a in pending["items"] if a["run_id"] == run["id"]]
    made.approval_id = str(found[0]["id"]) if found else None
    return made


async def _ticket(
    anna: httpx.AsyncClient,
    made: SeededAi,
    ai: Ai,
    space_id: str,
    wait_seconds: float,
    texts: AiTexts,
) -> str:
    statuses = (await call(anna, "GET", f"/api/spaces/{space_id}/ticket-statuses"))["items"]
    review = first(statuses, lambda s: s["category"] == "review", "review_status")
    ticket = await call(
        anna,
        "POST",
        f"/api/spaces/{space_id}/tickets",
        {"title": texts.ticket, "description_md": texts.ticket_text},
    )
    made.ticket_number = int(ticket["number"])
    key = f"HC-{ticket['number']}"
    replies = [
        _calls(("load_skill", {"name": texts.skill_name})),
        _calls(("set_ticket_status", {"key": key, "status": review["name"]})),
        {"content": texts.ticket_answer},
    ]
    assignee = {"type": "agent", "id": made.agents["otto"]}
    body = {"version": ticket["version"], "assignee": assignee}

    async def assign() -> object:
        return await call(anna, "PATCH", f"/api/tickets/{ticket['number']}", body)

    run = await _step(anna, made.agents["otto"], ai, replies, assign, wait_seconds)
    return str(run["id"])


async def _confirm(admin: httpx.AsyncClient, agent_id: str, tool: str) -> None:
    agent = await call(admin, "GET", f"/api/agents/{agent_id}")
    body = {"tools": [{"tool": tool, "policy": "confirm"}], "version": agent["version"]}
    await call(admin, "PUT", f"/api/agents/{agent_id}/tools", body)


async def _memory_page(client: httpx.AsyncClient, space_id: str) -> str | None:
    tree = await call(client, "GET", f"/api/spaces/{space_id}/pages/tree?limit=100")
    found = [
        p
        for p in tree["items"]
        if p["path"].startswith("_agenten/") and p["path"].endswith("/gedaechtnis")
    ]
    return str(found[0]["id"]) if found else None
