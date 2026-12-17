"""The demo's agents when the administration loads it (plan Schlusspaket decision 7):
where a model is assigned to everyone (the standard assignment), two agents in „Team
Nord“ with their level, membership and, once the library gives them, skills; never a
run (that costs money and ends unforeseeably). Through the public API only."""

from typing import Any

import httpx

from app.demo.api import call

AGENTS = (
    ("Hilda", 1, "viewer", "Beantwortet Fragen aus dem Handbuch."),
    ("Otto", 2, "editor", "Schreibt Protokolle und pflegt das Handbuch."),
)


async def build(
    admin: httpx.AsyncClient,
    *,
    space_id: str,
    responsible_id: str,
    skills: tuple[str, ...] = (),
) -> list[str]:
    """The agents' ids; none without a standard assignment. `skills`: skill ids
    assigned to each."""
    assignments: dict[str, Any] = await call(admin, "GET", "/api/ai/assignments")
    target = assignments["default"]
    if target is None:
        return []
    made: list[str] = []
    for name, level, role, intro in AGENTS:
        body = {
            "name": name,
            "intro": intro,
            "instructions": "Arbeite sorgfältig und antworte kurz auf Deutsch.",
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
        if skills:
            assign = {"skill_ids": list(skills), "version": agent["version"]}
            await call(admin, "PUT", f"/api/agents/{agent_id}/skills", assign)
        made.append(agent_id)
    return made
