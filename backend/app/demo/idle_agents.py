"""The demo's agents when the administration loads it (plan Schlusspaket decision 7,
Task 6 Step 5): where a model is assigned to everyone (the standard assignment), three
agents, each in the space of its team with its level, instructions and the skills of the
library that suit its work. These are adopted organisation-wide in the demo's language (a
name the organisation holds already is taken as it is, never overwritten; an archived one
is left out). Never a run (that costs money and ends unforeseeably). Through the public
API only."""

from dataclasses import dataclass
from typing import Any, Literal

import httpx

from app.demo.api import Locale, call

# Hilda's and Otto's intros, per language (also `ai.py`'s)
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
INSTRUCTIONS: dict[Locale, str] = {  # for the agents at work (`ai.py`)
    "de": "Arbeite sorgfältig und antworte kurz auf Deutsch.",
    "en": "Work carefully and answer briefly in English.",
}


@dataclass(frozen=True)
class IdleAgent:
    name: str
    space: Literal["north", "service"]
    responsible: str  # the person's key
    level: int
    role: str
    skills: tuple[str, ...]  # names in the library's manifest
    intro: str
    instructions: str


def agents(locale: Locale) -> tuple[IdleAgent, ...]:
    hilda, otto = INTROS[locale]
    hilda_does, otto_does, selma, selma_does = _TEXTS[locale]
    return (
        IdleAgent(
            "Hilda",
            "north",
            "anna",
            1,
            "viewer",
            ("policy-lookup", "kb-article"),
            hilda,
            hilda_does,
        ),
        IdleAgent(
            "Otto",
            "north",
            "anna",
            2,
            "editor",
            ("meeting-briefing", "process-doc", "status-report"),
            otto,
            otto_does,
        ),
        IdleAgent(
            "Selma",
            "service",
            "david",
            2,
            "editor",
            ("ticket-triage", "draft-response"),
            selma,
            selma_does,
        ),
    )


# Hilda's and Otto's instructions, Selma's intro and instructions
_TEXTS: dict[Locale, tuple[str, str, str, str]] = {
    "de": (
        "Beantworte Fragen aus dem Handbuch und den Seiten des Teams.\n"
        "- Antworte kurz und nenne die Seite, auf die du dich stützt.\n"
        "- Steht etwas nicht im Wiki, sag das offen und nenne, wer es wissen könnte.\n"
        "- Rate nicht bei Fristen, Beträgen und Rechten.",
        "Schreibe Protokolle und halte das Handbuch aktuell.\n"
        "- Ein Protokoll folgt der Vorlage auf der Seite „Besprechungen“.\n"
        "- Ändere Seiten nur als Vorschlag und begründe jede Änderung in einem Satz.\n"
        "- Aufgaben nennst du mit Person und Termin; fehlt eines davon, frag nach.",
        "Ordnet Anfragen im Kundenservice und entwirft Antworten.",
        "Hilf dem Kundenservice bei neuen Anfragen.\n"
        "- Schlage eine Dringlichkeit nach der Tabelle auf der Seite „Kundenservice“ vor.\n"
        "- Such zuerst, ob es schon ein Ticket oder eine Antwort auf der Seite „Häufige "
        "Fragen“ gibt.\n"
        "- Entwirf Antworten freundlich und ohne Fachwörter. Versprich keine Termine.",
    ),
    "en": (
        "Answer questions from the handbook and the team's pages.\n"
        "- Answer briefly and name the page you rely on.\n"
        "- If the wiki does not say, admit it and name who might know.\n"
        "- Never guess deadlines, amounts or rights.",
        "Write minutes and keep the handbook up to date.\n"
        "- Minutes follow the template on the page “Meetings”.\n"
        "- Change pages only as a proposal and give a reason for each change in one sentence.\n"
        "- Name tasks with a person and a date; if one is missing, ask.",
        "Sorts requests in customer service and drafts answers.",
        "Help customer service with new requests.\n"
        "- Suggest an urgency from the table on the page “Customer Service”.\n"
        "- First look for a ticket or an answer on the page “Frequent questions”.\n"
        "- Draft friendly answers without jargon. Never promise dates.",
    ),
}


async def build(
    admin: httpx.AsyncClient,
    *,
    space_id: str,
    service_space_id: str,
    ids: dict[str, str],
    locale: Locale = "de",
) -> list[str]:
    """The agents' ids; none without a standard assignment. `ids`: the people's by key."""
    assignments: dict[str, Any] = await call(admin, "GET", "/api/ai/assignments")
    target = assignments["default"]
    if target is None:
        return []
    team = agents(locale)
    skills = await _adopted(admin, tuple(name for one in team for name in one.skills), locale)
    made: list[str] = []
    for one in team:
        body = {
            "name": one.name,
            "intro": one.intro,
            "instructions": one.instructions,
            "connection_id": target["connection_id"],
            "model": target["model"],
            "responsible_user_id": ids[one.responsible],
            "status": "active",
            "level": one.level,
        }
        agent = await call(admin, "POST", "/api/agents", body)
        agent_id = str(agent["id"])
        member = {"member_type": "agent", "member_id": agent_id, "role": one.role}
        space = space_id if one.space == "north" else service_space_id
        await call(admin, "PUT", f"/api/spaces/{space}/members", member)
        if skill_ids := [skills[name] for name in one.skills if name in skills]:
            assign = {"skill_ids": skill_ids, "version": agent["version"]}
            await call(admin, "PUT", f"/api/agents/{agent_id}/skills", assign)
        made.append(agent_id)
    return made


async def _adopted(
    admin: httpx.AsyncClient, names: tuple[str, ...], locale: Locale
) -> dict[str, str]:
    """The ids by name of the organisation's active skills of these names, adopted from
    the library where the organisation has none of the name."""
    body = {"names": list(names), "space_id": None, "language": locale}
    result: dict[str, Any] = await call(admin, "POST", "/api/skill-library/adopt", body)
    ids = {str(item["name"]): str(item["skill_id"]) for item in result["adopted"]}
    for skipped in result["skipped"]:
        if skipped["reason"] != "exists":
            continue  # unknown or archived: nothing to assign
        entry: dict[str, Any] = await call(admin, "GET", f"/api/skill-library/{skipped['name']}")
        if entry["skill_id"] is not None:
            ids[skipped["name"]] = str(entry["skill_id"])
    return ids
