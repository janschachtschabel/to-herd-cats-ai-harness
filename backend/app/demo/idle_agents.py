"""The demo's agents when the administration loads it (plan Schlusspaket decision 7,
Task 6 Step 5): where a model is assigned to everyone (the standard assignment), the
library's `REVIEW_SKILLS` adopted organisation-wide (a name the organisation holds
already is taken as it is, never overwritten; an archived one is left out) and two
agents in the team space with their level, membership and those skills; never a run
(that costs money and ends unforeseeably). Through the public API only."""

from typing import Any

import httpx

from app.demo.api import Locale, call

# Hilda's and Otto's intros and their instructions, per language (also `ai.py`'s)
INTROS: dict[Locale, tuple[str, str]] = {
    "de": (
        "Beantwortet Fragen aus dem Handbuch.",
        "Schreibt Protokolle und pflegt das Handbuch.",
    ),
    "en": (
        "Answers questions from the handbook.",
        "Writes minutes and keeps the handbook up to date.",
    ),
}
INSTRUCTIONS: dict[Locale, str] = {
    "de": "Arbeite sorgfältig und antworte kurz auf Deutsch.",
    "en": "Work carefully and answer briefly in English.",
}


def agents(locale: Locale) -> tuple[tuple[str, int, str, str], ...]:
    hilda, otto = INTROS[locale]
    return (("Hilda", 1, "viewer", hilda), ("Otto", 2, "editor", otto))


AGENTS = agents("de")
# Two skills of the shipped library that suit the two agents' work (the manifest's names;
# `tests/test_demo_load.py` holds them to it).
REVIEW_SKILLS = ("documentation", "meeting-briefing")


async def build(
    admin: httpx.AsyncClient,
    *,
    space_id: str,
    responsible_id: str,
    skills: tuple[str, ...] = REVIEW_SKILLS,
    locale: Locale = "de",
) -> list[str]:
    """The agents' ids; none without a standard assignment. `skills`: names in the
    library, adopted and assigned to each agent."""
    assignments: dict[str, Any] = await call(admin, "GET", "/api/ai/assignments")
    target = assignments["default"]
    if target is None:
        return []
    skill_ids = await _adopted(admin, skills)
    made: list[str] = []
    for name, level, role, intro in agents(locale):
        body = {
            "name": name,
            "intro": intro,
            "instructions": INSTRUCTIONS[locale],
            "connection_id": target["connection_id"],
            "model": target["model"],
            "responsible_user_id": responsible_id,
            "status": "active",
            "level": level,
        }
        agent = await call(admin, "POST", "/api/agents", body)
        agent_id = str(agent["id"])
        member = {"member_type": "agent", "member_id": agent_id, "role": role}
        await call(admin, "PUT", f"/api/spaces/{space_id}/members", member)
        if skill_ids:
            assign = {"skill_ids": skill_ids, "version": agent["version"]}
            await call(admin, "PUT", f"/api/agents/{agent_id}/skills", assign)
        made.append(agent_id)
    return made


async def _adopted(admin: httpx.AsyncClient, names: tuple[str, ...]) -> list[str]:
    """The organisation's active skills of these names, adopted from the library where
    the organisation has none of the name."""
    if not names:
        return []
    result: dict[str, Any] = await call(
        admin, "POST", "/api/skill-library/adopt", {"names": list(names), "space_id": None}
    )
    ids = [str(item["skill_id"]) for item in result["adopted"]]
    for skipped in result["skipped"]:
        if skipped["reason"] != "exists":
            continue  # unknown or archived: nothing to assign
        entry: dict[str, Any] = await call(admin, "GET", f"/api/skill-library/{skipped['name']}")
        if entry["skill_id"] is not None:
            ids.append(str(entry["skill_id"]))
    return ids
