"""Who sees the skill library (plan Schlusspaket Task 6, S3-like hiding of skills):
without `ai.use` every library route answers like any skill route for an unknown id;
a space's moderator reads it for her space only; a space she cannot read is 404."""

from app.core.permissions import SpaceRole
from app.modules.spaces.repository import SpaceRepository
from tests.factories_skills import Lab
from tests.factories_spaces import principal_of
from tests.route_table import BODIES, ROUTES, concrete

LIBRARY = "/api/skill-library"
NAME = "competitive-brief"


async def test_without_ai_every_library_route_is_like_an_unknown_skill(lab: Lab) -> None:
    gast = lab.bench.people.users["gast"]
    await SpaceRepository(lab.bench.session).set_member(
        lab.space.id, principal_of(gast), SpaceRole.MODERATOR
    )
    routes = [(m, t) for m, t, guard in ROUTES if t.startswith(LIBRARY)]
    assert len(routes) == 4 and all(
        guard == "skill" for _, t, guard in ROUTES if t.startswith(LIBRARY)
    )
    for method, template in routes:
        path = concrete(template)
        body = BODIES.get((method, template))
        response = await lab.gast.request(method, path, json=body)
        assert response.status_code == 404, (method, template, response.text)
        assert response.json()["error"]["code"] == "skill.not_found"


async def test_a_moderator_reads_the_library_for_her_space_not_the_organisation(
    lab: Lab,
) -> None:
    mine = await lab.alice.get(LIBRARY, params={"space_id": lab.space_id})
    assert mine.status_code == 200 and mine.json()["items"]
    detail = await lab.alice.get(f"{LIBRARY}/{NAME}", params={"space_id": lab.space_id})
    assert detail.status_code == 200
    for path in (LIBRARY, f"{LIBRARY}/{NAME}"):
        org_wide = await lab.alice.get(path)
        assert (org_wide.status_code, org_wide.json()["error"]["code"]) == (
            403,
            "auth.permission_denied",
        ), path


async def test_a_space_one_cannot_read_is_not_found(lab: Lab) -> None:
    for path in (LIBRARY, f"{LIBRARY}/{NAME}"):
        response = await lab.carol.get(path, params={"space_id": lab.space_id})
        assert (response.status_code, response.json()["error"]["code"]) == (
            404,
            "space.not_found",
        ), path


async def test_a_category_outside_the_list_is_refused(lab: Lab) -> None:
    response = await lab.admin.get(LIBRARY, params={"category": "astrology"})
    assert response.status_code == 422
