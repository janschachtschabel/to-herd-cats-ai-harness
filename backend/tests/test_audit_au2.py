"""Audit AU2: rights and privacy across the modules."""

import asyncio
import io
import json
import uuid
import zipfile
from typing import Any

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.actor import Actor
from app.core.principal import Principal, SystemRole
from app.modules.ai.models import AiPolicy
from app.modules.spaces.models import Space
from app.modules.users.models import User
from app.modules.users.schemas import UserUpdate
from app.modules.users.service import UserService
from tests.factories import PASSWORD
from tests.factories_wiki import Wiki, new_page, publish
from tests.real_db import MakeRealClient, RealDb, waiting_for_locks


async def _export(wiki: Wiki) -> bytes:
    r = await wiki.admin.get(f"/api/spaces/{wiki.space_id}/export")
    assert r.status_code == 200, r.text
    return r.content


async def test_a_page_locked_for_ai_stays_locked_through_export_and_import(wiki: Wiki) -> None:
    """AU2-1: the space's own export, imported again, brings the page and its file back
    open to AI (the search, agents, the semantic index), without a word in the result."""
    page = await publish(wiki.admin, await new_page(wiki.admin, wiki.space_id, "Gehaelter"))
    r = await wiki.admin.post(
        f"/api/pages/{page['id']}/attachments",
        params={"filename": "liste.txt"},
        content=b"geheim",
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 201, r.text
    r = await wiki.admin.put(
        f"/api/attachments/{r.json()['id']}/ai-lock",
        json={"no_ai": True, "version": r.json()["version"]},
    )
    assert r.status_code == 200, r.text
    page = (await wiki.admin.get(f"/api/pages/{page['id']}")).json()
    r = await wiki.admin.put(
        f"/api/pages/{page['id']}/ai-lock", json={"no_ai": True, "version": page["version"]}
    )
    assert r.status_code == 200, r.text

    data = await _export(wiki)
    assert "gehaelter.md" in zipfile.ZipFile(io.BytesIO(data)).namelist()
    made = await wiki.admin.post("/api/spaces", json={"name": "Kopie", "kind": "team"})
    assert made.status_code == 201, made.text
    target = made.json()["id"]
    r = await wiki.admin.post(
        f"/api/spaces/{target}/import", content=data, headers={"Content-Type": "application/zip"}
    )
    assert r.status_code == 200, r.text
    assert (r.json()["created"], r.json()["attachments"]) == (1, 1)

    tree = (await wiki.admin.get(f"/api/spaces/{target}/pages/tree")).json()["items"]
    copy = (await wiki.admin.get(f"/api/pages/{tree[0]['id']}")).json()
    files = (await wiki.admin.get(f"/api/pages/{copy['id']}/attachments")).json()["items"]
    assert copy["no_ai"] is True
    assert files[0]["no_ai"] is True


async def test_a_sign_in_during_a_password_reset_does_not_outlive_it(
    real_db: RealDb, make_real_client: MakeRealClient
) -> None:
    """AU2-2: an admin's reset ends every session; a sign-in with the old password whose
    second look at the person falls into the reset's transaction leaves one behind."""
    factory = real_db.database.session_factory
    async with factory() as s:
        owner = (await s.scalars(select(User).where(User.email == real_db.owner_email))).one()
        member = (await s.scalars(select(User).where(User.email == real_db.member_email))).one()
    actor = Actor(owner.org_id, Principal.user(owner.id), SystemRole.OWNER, frozenset())
    client = await make_real_client()
    async with factory() as resetting:
        await UserService(resetting).update(
            actor, member.id, UserUpdate(password="a wholly new Kennwort 91"), member.version
        )
        body = {"email": real_db.member_email, "password": PASSWORD}
        login = asyncio.create_task(client.post("/api/auth/login", json=body))
        await waiting_for_locks(real_db, 1)
        await resetting.commit()
    answer = await login
    assert (await client.get("/api/auth/me")).status_code == 401, answer.status_code


def _zip(files: dict[str, bytes | str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


async def _import(wiki: Wiki, data: bytes) -> tuple[dict[str, Any], dict[str, tuple[bool, bool]]]:
    """Into a new space: the result, and per page whether it and its file are locked."""
    made = await wiki.admin.post("/api/spaces", json={"name": "Kopie", "kind": "team"})
    target = made.json()["id"]
    r = await wiki.admin.post(f"/api/spaces/{target}/import", content=data)
    assert r.status_code == 200, r.text
    found = {}
    for node in (await wiki.admin.get(f"/api/spaces/{target}/pages/tree")).json()["items"]:
        page = (await wiki.admin.get(f"/api/pages/{node['id']}")).json()
        files = (await wiki.admin.get(f"/api/pages/{page['id']}/attachments")).json()["items"]
        found[page["slug"]] = (page["no_ai"], any(f["no_ai"] for f in files))
    return r.json(), found


async def test_a_space_closed_to_ai_exports_everything_locked(
    wiki: Wiki, session: AsyncSession
) -> None:
    """AU2-1: the policy `none` stays with the space; its pages and files leave locked."""
    page = await new_page(wiki.admin, wiki.space_id, "Offen", content_md="Text")
    r = await wiki.admin.post(
        f"/api/pages/{page['id']}/attachments", params={"filename": "a.txt"}, content=b"geheim"
    )
    assert r.status_code == 201, r.text
    _, open_ = await _import(wiki, await _export(wiki))
    assert open_ == {"offen": (False, False)}
    await session.execute(
        update(Space).where(Space.id == uuid.UUID(wiki.space_id)).values(ai_policy=AiPolicy.NONE)
    )
    result, locked = await _import(wiki, await _export(wiki))
    assert locked == {"offen": (True, True)}
    assert result["locked"] == 2
    single = (await wiki.admin.get(f"/api/pages/{page['id']}/export")).text
    assert "\nno_ai: true\n" in single


@pytest.mark.parametrize(
    ("line", "locked"),
    [
        ("", False),
        ("no_ai: false", False),
        ("no_ai: true", True),
        ('no_ai: "yes"', True),
        ("no_ai:", True),
        ("no_ai: {since: 2026}", True),
        ("no_ai: [", True),
    ],
)
async def test_front_matter_locks_in_doubt(wiki: Wiki, line: str, locked: bool) -> None:
    result, found = await _import(wiki, _zip({"a.md": f"---\ntitle: A\n{line}\n---\nText"}))
    assert found == {"a": (locked, False)}
    assert result["locked"] == int(locked)


@pytest.mark.parametrize("manifest", ["{not json", "locks another", "names nothing"])
async def test_a_file_the_manifest_leaves_in_doubt_arrives_locked(
    wiki: Wiki, manifest: str
) -> None:
    """A manifest that cannot be read, or that locks files but does not know this one."""
    old = str(uuid.uuid4())
    if manifest == "locks another":
        listed = {"_attachments/a/alt.txt": old}
        manifest = json.dumps({"attachments": listed, "no_ai": [old]})
    elif manifest == "names nothing":
        manifest = json.dumps({"attachments": {}, "no_ai": "all"})
    files: dict[str, bytes | str] = {
        "a.md": "# A\n",
        "_attachments/a/neu.txt": b"geheim",
        "_attachments/manifest.json": manifest,
    }
    _, found = await _import(wiki, _zip(files))
    assert found == {"a": (False, True)}
