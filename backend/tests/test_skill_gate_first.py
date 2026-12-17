"""Review RM-11: whoever sees nothing of skills (no `ai.use`, no `skill.manage`) learns
nothing of a skill route's fields either. The gate is each router's dependency, judged
before the path, the query and the body (as the demo's routes, review RW2-1): a bad
request answers the same 404 as a good one."""

import uuid

from httpx import AsyncClient

from tests.factories_skills import Lab

NOBODY = uuid.UUID(int=7)


async def _hidden(client: AsyncClient, method: str, path: str, code: str, **kw: object) -> None:
    response = await client.request(method, path, **kw)  # type: ignore[arg-type]
    assert response.status_code == 404, (method, path, response.text)
    assert response.json()["error"]["code"] == code


async def test_the_skill_routes_judge_the_gate_first(lab: Lab) -> None:
    code = "skill.not_found"
    await _hidden(lab.gast, "POST", "/api/skills", code, json={"bogus": 1})
    await _hidden(lab.gast, "GET", "/api/skills?state=bogus&limit=1000", code)
    await _hidden(lab.gast, "PATCH", "/api/skills/not-an-id", code, json={})
    await _hidden(lab.gast, "GET", "/api/skills/not-an-id/versions/x", code)


async def test_the_transfer_routes_judge_the_gate_first(lab: Lab) -> None:
    code = "skill.not_found"
    await _hidden(lab.gast, "POST", "/api/skills/import?space_id=bogus", code, content=b"x")
    await _hidden(lab.gast, "GET", "/api/skills/not-an-id/export", code)


async def test_the_library_routes_judge_the_gate_first(lab: Lab) -> None:
    code = "skill.not_found"
    await _hidden(lab.gast, "GET", "/api/skill-library?category=bogus", code)
    await _hidden(lab.gast, "GET", "/api/skill-library/x?space_id=bogus", code)
    await _hidden(lab.gast, "POST", "/api/skill-library/adopt", code, json={"names": 5})
    await _hidden(lab.gast, "POST", "/api/skill-library/x/refresh", code, json={})


async def test_the_proposal_routes_judge_the_gate_first(lab: Lab) -> None:
    await _hidden(lab.gast, "GET", "/api/skill-proposals?state=bogus", "skill.not_found")
    code = "skill_proposal.not_found"
    await _hidden(lab.gast, "GET", "/api/skill-proposals/not-an-id", code)
    for verb in ("accept", "reject"):
        await _hidden(lab.gast, "POST", f"/api/skill-proposals/{NOBODY}/{verb}", code, json={})
