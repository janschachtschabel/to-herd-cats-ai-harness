"""The skill library over the API (plan Schlusspaket Task 6, decisions 12 and 13): who
manages a target's skills lists the shipped library against that target and adopts
skills from it. An adopted skill is an ordinary skill made by the adopter; nothing of
the library is ever made, assigned or overwritten on its own (S4)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.audit.models import AuditLog
from app.modules.skills.library import library
from tests.factories_skills import SKILLS, Lab, made

LIBRARY = "/api/skill-library"
NAME = "competitive-brief"


async def _audit(session: AsyncSession, action: str) -> list[AuditLog]:
    rows = await session.scalars(
        select(AuditLog).where(AuditLog.action == action).order_by(AuditLog.id)
    )
    return list(rows)


async def _adopt(lab: Lab, *names: str, space_id: str | None = None) -> dict:  # type: ignore[type-arg]
    response = await lab.admin.post(
        f"{LIBRARY}/adopt", json={"names": list(names), "space_id": space_id}
    )
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


async def test_the_list_pages_and_says_what_is_adopted(lab: Lab) -> None:
    names = sorted(e.name for e in library().entries())
    first = (await lab.admin.get(LIBRARY, params={"limit": 10})).json()
    assert [e["name"] for e in first["items"]] == names[:10]
    assert first["next_cursor"]
    second = (
        await lab.admin.get(LIBRARY, params={"limit": 10, "cursor": first["next_cursor"]})
    ).json()
    assert [e["name"] for e in second["items"]] == names[10:20]
    entry = next(e for e in first["items"] + second["items"] if e["name"] == NAME)
    assert entry["state"] == "available" and entry["skill_id"] is None
    assert entry["title"]["de"] and entry["summary"]["en"] and entry["description"]
    assert entry["category"] == "product"
    await _adopt(lab, NAME)
    products = (await lab.admin.get(LIBRARY, params={"category": "product", "limit": 100})).json()
    assert {e["category"] for e in products["items"]} == {"product"}
    adopted = next(e for e in products["items"] if e["name"] == NAME)
    assert adopted["state"] == "adopted" and adopted["skill_version"] == 1
    # The space's view is its own: nothing adopted there yet.
    in_space = (
        await lab.alice.get(LIBRARY, params={"space_id": lab.space_id, "limit": 100})
    ).json()
    assert next(e for e in in_space["items"] if e["name"] == NAME)["state"] == "available"


async def test_the_detail_names_its_source_and_licence(lab: Lab) -> None:
    response = await lab.admin.get(f"{LIBRARY}/{NAME}")
    assert response.status_code == 200, response.text
    body = response.json()
    entry = library().get(NAME)
    assert entry is not None
    assert body["content"] == entry.texts["en"].content and body["state"] == "available"
    assert body["source"]["license"] == "Apache-2.0"
    assert body["source"]["repository"] == "https://github.com/anthropics/knowledge-work-plugins"
    assert body["source"]["path"] == entry.source_path and len(body["source"]["commit"]) == 40
    unknown = await lab.admin.get(f"{LIBRARY}/no-such-skill")
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (
        404,
        "skill_library.not_found",
    )


async def test_adopting_makes_ordinary_skills_by_the_adopter(
    lab: Lab, session: AsyncSession
) -> None:
    result = await _adopt(lab, NAME, "write-spec", space_id=lab.space_id)
    assert result["skipped"] == []
    assert [a["name"] for a in result["adopted"]] == [NAME, "write-spec"]
    skill = (await lab.admin.get(f"{SKILLS}/{result['adopted'][0]['skill_id']}")).json()
    entry = library().get(NAME)
    assert entry is not None
    admin = lab.bench.people.users["admin"]
    assert skill["author"]["id"] == str(admin.id) and skill["version"] == 1
    assert skill["space_id"] == lab.space_id and skill["state"] == "active"
    assert (skill["content"], skill["description"]) == (
        entry.texts["en"].content,
        entry.texts["en"].description,
    )
    assigned = await lab.admin.get(f"/api/agents/{lab.bench.agent.id}/skills")
    assert assigned.json()["skills"] == []
    [entry_log] = await _audit(session, "skill.library_adopted")
    assert entry_log.details == {
        "space_id": lab.space_id,
        "adopted": [NAME, "write-spec"],
        "skipped": 0,
        "language": "en",
    }
    assert len(await _audit(session, "skill.created")) == 2


async def test_an_own_skill_of_the_same_name_is_never_overwritten(lab: Lab) -> None:
    own = await made(lab.admin, name=NAME, description="Mine.", content="# Mine\n")
    result = await _adopt(lab, NAME)
    assert result == {"adopted": [], "skipped": [{"name": NAME, "reason": "exists"}]}
    after = (await lab.admin.get(f"{SKILLS}/{own['id']}")).json()
    assert (after["content"], after["version"]) == ("# Mine\n", 1)
    shown = (await lab.admin.get(f"{LIBRARY}/{NAME}")).json()
    assert (shown["state"], shown["skill_id"], shown["skill_version"]) == ("differs", own["id"], 1)


async def test_an_archived_skill_of_the_name_is_skipped_as_archived(lab: Lab) -> None:
    own = await made(lab.admin, name=NAME)
    archived = await lab.admin.post(f"{SKILLS}/{own['id']}/archive", json={"version": 1})
    assert archived.status_code == 200
    result = await _adopt(lab, NAME)
    assert result["skipped"] == [{"name": NAME, "reason": "archived"}]
    shown = (await lab.admin.get(f"{LIBRARY}/{NAME}")).json()
    assert (shown["state"], shown["skill_id"]) == ("archived", own["id"])


async def test_refresh_writes_a_new_version_at_the_given_version(
    lab: Lab, session: AsyncSession
) -> None:
    own = await made(lab.admin, name=NAME, content="# Old\n")
    stale = await lab.admin.post(
        f"{LIBRARY}/{NAME}/refresh", json={"skill_id": own["id"], "version": 0}
    )
    assert (stale.status_code, stale.json()["error"]["code"]) == (409, "skill.version_conflict")
    fresh = await lab.admin.post(
        f"{LIBRARY}/{NAME}/refresh", json={"skill_id": own["id"], "version": 1}
    )
    assert fresh.status_code == 200, fresh.text
    entry = library().get(NAME)
    assert entry is not None
    assert fresh.json()["content"] == entry.texts["en"].content and fresh.json()["version"] == 2
    versions = (await lab.admin.get(f"{SKILLS}/{own['id']}/versions")).json()["items"]
    assert [v["number"] for v in versions] == [2, 1]
    shown = (await lab.admin.get(f"{LIBRARY}/{NAME}")).json()
    assert shown["state"] == "adopted"
    assert len(await _audit(session, "skill.updated")) == 1


async def test_refresh_refuses_a_skill_of_another_name(lab: Lab) -> None:
    own = await made(lab.admin, name="pdf-tools")
    refused = await lab.admin.post(
        f"{LIBRARY}/{NAME}/refresh", json={"skill_id": own["id"], "version": 1}
    )
    assert (refused.status_code, refused.json()["error"]["code"]) == (
        422,
        "skill_library.name_mismatch",
    )
    unchanged = (await lab.admin.get(f"{SKILLS}/{own['id']}")).json()
    assert unchanged["version"] == 1


async def test_unknown_names_are_skipped_not_fatal(lab: Lab) -> None:
    result = await _adopt(lab, "no-such-skill", NAME, NAME)
    assert [a["name"] for a in result["adopted"]] == [NAME]
    assert result["skipped"] == [{"name": "no-such-skill", "reason": "unknown"}]


async def test_adopting_into_a_space_needs_its_rights(lab: Lab) -> None:
    body = {"names": [NAME], "space_id": lab.space_id}
    bob = await lab.bob.post(f"{LIBRARY}/adopt", json=body)
    assert (bob.status_code, bob.json()["error"]["code"]) == (403, "auth.permission_denied")
    carol = await lab.carol.post(f"{LIBRARY}/adopt", json=body)
    assert (carol.status_code, carol.json()["error"]["code"]) == (404, "space.not_found")
    alice = await lab.alice.post(f"{LIBRARY}/adopt", json=body)
    assert alice.status_code == 200 and alice.json()["adopted"][0]["name"] == NAME
    org_wide = await lab.alice.post(f"{LIBRARY}/adopt", json={"names": [NAME]})
    assert org_wide.status_code == 403


async def test_the_language_picks_the_texts_that_are_shown_and_adopted(lab: Lab) -> None:
    entry = library().get(NAME)
    assert entry is not None
    german, english = entry.texts["de"], entry.texts["en"]
    assert german.content != english.content and german.description != english.description
    shown = (await lab.admin.get(f"{LIBRARY}/{NAME}", params={"language": "de"})).json()
    assert (shown["language"], shown["content"]) == ("de", german.content)
    listed = (await lab.admin.get(LIBRARY, params={"language": "de", "limit": 100})).json()
    row = next(e for e in listed["items"] if e["name"] == NAME)
    assert (row["description"], row["skill_language"]) == (german.description, None)

    body = {"names": [NAME], "language": "de"}
    adopted = (await lab.admin.post(f"{LIBRARY}/adopt", json=body)).json()["adopted"]
    skill = (await lab.admin.get(f"{SKILLS}/{adopted[0]['skill_id']}")).json()
    assert (skill["content"], skill["description"]) == (german.content, german.description)
    # The library knows its own text in either language, whichever one asks in.
    for language in ("de", "en"):
        now = (await lab.admin.get(f"{LIBRARY}/{NAME}", params={"language": language})).json()
        assert (now["state"], now["skill_language"], now["language"]) == (
            "adopted",
            "de",
            language,
        )


async def test_refresh_changes_an_adopted_skill_to_the_other_language(lab: Lab) -> None:
    entry = library().get(NAME)
    assert entry is not None
    skill_id = (await _adopt(lab, NAME))["adopted"][0]["skill_id"]
    body = {"skill_id": skill_id, "version": 1, "language": "de"}
    changed = await lab.admin.post(f"{LIBRARY}/{NAME}/refresh", json=body)
    assert changed.status_code == 200, changed.text
    assert (changed.json()["content"], changed.json()["version"]) == (entry.texts["de"].content, 2)
    shown = (await lab.admin.get(f"{LIBRARY}/{NAME}")).json()
    assert (shown["state"], shown["skill_language"]) == ("adopted", "de")
    # A client that names no language keeps the one the skill holds.
    again = {"skill_id": skill_id, "version": 2}
    kept = await lab.admin.post(f"{LIBRARY}/{NAME}/refresh", json=again)
    assert kept.json()["content"] == entry.texts["de"].content
    # An archived one is archived, whatever language it was adopted in.
    row = await lab.admin.get(f"/api/skills/{skill_id}")
    archive = {"version": row.json()["version"]}
    assert (await lab.admin.post(f"{SKILLS}/{skill_id}/archive", json=archive)).status_code == 200
    gone = (await lab.admin.get(f"{LIBRARY}/{NAME}")).json()
    assert (gone["state"], gone["skill_language"]) == ("archived", None)


async def test_a_language_the_library_lacks_is_refused(lab: Lab) -> None:
    asked = await lab.admin.get(f"{LIBRARY}/{NAME}", params={"language": "fr"})
    assert asked.status_code == 422
    body = {"names": [NAME], "language": "fr"}
    assert (await lab.admin.post(f"{LIBRARY}/adopt", json=body)).status_code == 422
