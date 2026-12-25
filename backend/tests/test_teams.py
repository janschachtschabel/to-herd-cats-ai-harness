"""Teams (spec 2026-12-25-teams-design): a group kept as a team, made together with its
people and its space, and the spaces that belong to it."""

import uuid

from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.principal import Principal
from app.modules.audit.models import AuditLog
from app.modules.groups.models import Group
from app.modules.groups.repository import GroupRepository
from app.modules.spaces.models import Space
from app.modules.users.models import User
from tests.factories_groups import MakeGroup
from tests.factories_spaces import MakeSpace, personal_space_of

TEAMS = "/api/teams"
SPACES = "/api/spaces"
GROUPS = "/api/admin/groups"


async def _team(make_group: MakeGroup, name: str, *people: User) -> Group:
    group = await make_group(name, members=people)
    group.is_team = True
    return group


async def _groups_in(client: AsyncClient, space_id: object) -> dict[str, str]:
    items = (await client.get(f"{SPACES}/{space_id}/members")).json()["items"]
    return {m["member_id"]: m["role"] for m in items if m["member_type"] == "group"}


async def test_a_team_is_made_with_its_people_and_its_space(
    owner: AsyncClient, member_client: AsyncClient, member: User
) -> None:
    body = {"name": "IT", "description": "Technik", "member_ids": [str(member.id)] * 2}
    r = await owner.post(TEAMS, json=body)
    assert r.status_code == 201, r.text
    team, space = r.json()["team"], r.json()["space"]
    assert (team["name"], team["description"], team["is_team"]) == ("IT", "Technik", True)
    assert (space["kind"], space["name"], space["my_role"]) == ("team", "IT", "admin")
    assert space["team"] == {"id": team["id"], "name": "IT"}
    assert await _groups_in(owner, space["id"]) == {team["id"]: "editor"}
    seen = (await member_client.get(f"{SPACES}/{space['id']}")).json()
    assert (seen["my_role"], seen["team"]["name"]) == ("editor", "IT")


async def test_a_team_takes_an_existing_space_or_none(
    owner: AsyncClient, make_space: MakeSpace, session: AsyncSession
) -> None:
    space = await make_space("open", "Marketing-Wissen")
    body = {"name": "Marketing", "space_id": str(space.id), "role": "moderator"}
    made = (await owner.post(TEAMS, json=body)).json()
    assert (made["space"]["id"], made["space"]["kind"]) == (str(space.id), "open")
    assert await _groups_in(owner, space.id) == {made["team"]["id"]: "moderator"}
    none = await owner.post(TEAMS, json={"name": "Vertrieb", "create_space": False})
    assert none.status_code == 201 and none.json()["space"] is None
    assert await session.scalar(select(func.count()).where(Space.name == "Vertrieb")) == 0


async def test_a_refused_team_says_why(
    owner: AsyncClient, member: User, make_space: MakeSpace, session: AsyncSession
) -> None:
    taken = await owner.post(TEAMS, json={"name": "IT"})
    assert taken.status_code == 201
    r = await owner.post(TEAMS, json={"name": "IT"})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "groups.name_taken")
    r = await owner.post(TEAMS, json={"name": "A", "member_ids": [str(uuid.uuid4())]})
    assert (r.status_code, r.json()["error"]["code"]) == (404, "users.not_found")
    own = await personal_space_of(session, member)
    r = await owner.post(TEAMS, json={"name": "B", "space_id": str(own.id)})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "spaces.personal_no_team")
    both = {"name": "C", "space_id": str(own.id), "create_space": True}
    assert (await owner.post(TEAMS, json=both)).status_code == 422
    assert (await owner.post(TEAMS, json={"name": "   "})).status_code == 422


async def test_only_who_manages_groups_makes_teams_and_guests_list_none(
    member_client: AsyncClient, guest_client: AsyncClient, make_group: MakeGroup
) -> None:
    await _team(make_group, "it")
    await _team(make_group, "Marketing")
    await make_group("Betriebsrat")
    assert (await member_client.post(TEAMS, json={"name": "X"})).status_code == 403
    assert (await guest_client.get(TEAMS)).status_code == 403
    first = (await member_client.get(TEAMS, params={"limit": 1})).json()
    rest = await member_client.get(TEAMS, params={"cursor": first["next_cursor"]})
    names = [t["name"] for t in first["items"] + rest.json()["items"]]
    assert names == ["it", "Marketing"]


async def test_a_space_joins_a_team_and_the_team_becomes_a_member(
    owner: AsyncClient, make_group: MakeGroup, team_space: Space
) -> None:
    team = await _team(make_group, "IT")
    url = f"{SPACES}/{team_space.id}"
    r = await owner.patch(url, json={"team_id": str(team.id), "version": 1})
    assert r.json()["team"] == {"id": str(team.id), "name": "IT"}
    assert await _groups_in(owner, team_space.id) == {str(team.id): "editor"}
    # Letting go of the team keeps its membership.
    r = await owner.patch(url, json={"team_id": None, "version": 2})
    assert r.json()["team"] is None
    assert await _groups_in(owner, team_space.id) == {str(team.id): "editor"}


async def test_joining_a_team_keeps_the_role_it_has(
    owner: AsyncClient, make_group: MakeGroup, make_space: MakeSpace
) -> None:
    team = await _team(make_group, "IT")
    space = await make_space("team", "Betrieb", members=[(team, "viewer")])
    r = await owner.patch(f"{SPACES}/{space.id}", json={"team_id": str(team.id), "version": 1})
    assert r.status_code == 200
    assert await _groups_in(owner, space.id) == {str(team.id): "viewer"}


async def test_a_team_that_leaves_a_space_no_longer_holds_it(
    owner: AsyncClient, make_group: MakeGroup, make_space: MakeSpace
) -> None:
    team, other = await _team(make_group, "IT"), await make_group("Andere")
    made = {"kind": "team", "name": "Betrieb", "team_id": str(team.id)}
    space = (await owner.post(SPACES, json=made)).json()
    assert space["team"]["name"] == "IT"
    url = f"{SPACES}/{space['id']}"
    await owner.put(
        f"{url}/members",
        json={"member_type": "group", "member_id": str(other.id), "role": "viewer"},
    )
    await owner.delete(f"{url}/members/group/{other.id}")
    assert (await owner.get(url)).json()["team"]["name"] == "IT"
    await owner.delete(f"{url}/members/group/{team.id}")
    after = (await owner.get(url)).json()
    assert after["team"] is None and after["version"] > space["version"]


async def test_only_teams_can_hold_a_space(
    owner: AsyncClient,
    make_group: MakeGroup,
    team_space: Space,
    owner_user: User,
    session: AsyncSession,
) -> None:
    group = await make_group("Betriebsrat")
    url = f"{SPACES}/{team_space.id}"
    for wrong in (group.id, uuid.uuid4()):
        r = await owner.patch(url, json={"team_id": str(wrong), "version": 1})
        assert (r.status_code, r.json()["error"]["code"]) == (404, "teams.not_found")
    team = await _team(make_group, "IT")
    own = await personal_space_of(session, owner_user)
    r = await owner.patch(f"{SPACES}/{own.id}", json={"team_id": str(team.id), "version": 1})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "spaces.personal_no_team")


async def test_a_group_becomes_a_team_and_back(
    owner: AsyncClient, make_group: MakeGroup, team_space: Space
) -> None:
    group = await make_group("Redaktion")
    url = f"{GROUPS}/{group.id}"
    made = await owner.patch(url, json={"is_team": True, "version": 1})
    assert made.json()["is_team"] is True
    space = f"{SPACES}/{team_space.id}"
    await owner.patch(space, json={"team_id": str(group.id), "version": 1})
    back = await owner.patch(url, json={"is_team": False, "version": 2})
    assert back.json()["is_team"] is False
    assert (await owner.get(space)).json()["team"] is None
    assert await _groups_in(owner, team_space.id) == {str(group.id): "editor"}
    assert (await owner.patch(url, json={"is_team": None, "version": 3})).status_code == 422


async def test_a_space_that_loses_its_team_says_so_in_its_own_audit(
    owner: AsyncClient, session: AsyncSession
) -> None:
    ended = []
    for name in ("IT", "Vertrieb"):
        made = (await owner.post(TEAMS, json={"name": name})).json()
        ended.append((made["team"]["id"], made["space"]["id"]))
    await owner.patch(f"{GROUPS}/{ended[0][0]}", json={"is_team": False, "version": 1})
    await owner.delete(f"{GROUPS}/{ended[1][0]}")
    for team_id, space_id in ended:
        stmt = select(AuditLog).where(
            AuditLog.action == "space.updated", AuditLog.target_id == uuid.UUID(space_id)
        )
        row = (await session.scalars(stmt)).one()
        assert row.details == {"changes": {"team_id": {"from": team_id, "to": None}}}


async def test_deleting_a_team_keeps_its_space(owner: AsyncClient, session: AsyncSession) -> None:
    made = (await owner.post(TEAMS, json={"name": "IT"})).json()
    assert (await owner.delete(f"{GROUPS}/{made['team']['id']}")).status_code == 204
    session.expire_all()
    space = (await owner.get(f"{SPACES}/{made['space']['id']}")).json()
    assert space["team"] is None
    assert await _groups_in(owner, space["id"]) == {}


async def test_spaces_of_a_team_only_as_far_as_one_sees_them(
    owner: AsyncClient, member_client: AsyncClient, make_space: MakeSpace
) -> None:
    made = (await owner.post(TEAMS, json={"name": "IT"})).json()
    open_one = await make_space("open", "Hilfe")
    team_id = made["team"]["id"]
    await owner.patch(f"{SPACES}/{open_one.id}", json={"team_id": team_id, "version": 1})
    await make_space("open", "Anderes")

    async def names(client: AsyncClient) -> set[str]:
        page = await client.get(SPACES, params={"team_id": team_id})
        return {s["name"] for s in page.json()["items"]}

    assert await names(owner) == {"IT", "Hilfe"}
    assert await names(member_client) == {"Hilfe"}


async def test_people_show_their_teams_and_never_plain_groups(
    owner: AsyncClient, member: User, owner_user: User, make_group: MakeGroup
) -> None:
    it = await _team(make_group, "IT", member, owner_user)
    await _team(make_group, "Marketing", member)
    council = await make_group("Betriebsrat", members=[member])
    people = {p["id"]: p for p in (await owner.get("/api/people")).json()["items"]}
    assert [t["name"] for t in people[str(member.id)]["teams"]] == ["IT", "Marketing"]
    assert [t["name"] for t in people[str(owner_user.id)]["teams"]] == ["IT"]
    profile = (await owner.get(f"/api/people/{member.id}")).json()
    assert [t["name"] for t in profile["teams"]] == ["IT", "Marketing"]
    in_it = await owner.get("/api/people", params={"team_id": str(it.id)})
    assert {p["id"] for p in in_it.json()["items"]} == {str(member.id), str(owner_user.id)}
    # A plain group answers like no team at all: nobody learns who is in it.
    hidden = await owner.get("/api/people", params={"team_id": str(council.id)})
    assert hidden.json()["items"] == []


async def test_who_left_shows_no_teams(
    owner: AsyncClient, member: User, make_group: MakeGroup, session: AsyncSession
) -> None:
    await _team(make_group, "IT", member)
    member.is_active = False
    await session.flush()
    assert (await owner.get(f"/api/people/{member.id}")).json()["teams"] == []


async def test_making_a_team_is_audited(
    owner: AsyncClient, member: User, session: AsyncSession
) -> None:
    made = (await owner.post(TEAMS, json={"name": "IT", "member_ids": [str(member.id)]})).json()
    rows = (await session.scalars(select(AuditLog).order_by(AuditLog.id))).all()
    actions = [r.action for r in rows]
    for action in ("group.created", "group.member_added", "space.created", "space.member_set"):
        assert action in actions
    created = next(r for r in rows if r.action == "space.created")
    assert created.details["team_id"] == made["team"]["id"]
    ids = await GroupRepository(session).group_ids_for(Principal.user(member.id))
    assert ids == {uuid.UUID(made["team"]["id"])}


async def test_a_space_another_team_has_stays_with_it(owner: AsyncClient) -> None:
    it = (await owner.post(TEAMS, json={"name": "IT"})).json()
    r = await owner.post(TEAMS, json={"name": "Netz", "space_id": it["space"]["id"]})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "spaces.team_taken")
    space = (await owner.get(f"{SPACES}/{it['space']['id']}")).json()
    assert space["team"]["name"] == "IT"


async def test_who_does_not_manage_a_space_does_not_place_it(
    member_client: AsyncClient, make_group: MakeGroup, open_space: Space
) -> None:
    team = await _team(make_group, "IT")
    body = {"team_id": str(team.id), "version": 1}
    r = await member_client.patch(f"{SPACES}/{open_space.id}", json=body)
    assert r.status_code == 403
