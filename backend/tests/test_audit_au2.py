"""Audit AU2: rights and privacy across the modules."""

import asyncio
import io
import zipfile

from sqlalchemy import select

from app.core.actor import Actor
from app.core.principal import Principal, SystemRole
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
