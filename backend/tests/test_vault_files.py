"""The files of a vault: which page holds them, that they never lose their lock for AI on the
way, and that every system can write their names."""

import uuid

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wiki.models import Attachment, Page
from tests.factories_vault import Vault, vault
from tests.factories_wiki import new_page, publish
from tests.test_vault_zip import PNG

__all__ = ["vault"]

DRAFT = "---\nstatus: draft\n---\n"


async def upload(client: AsyncClient, page_id: object, name: str = "geheim.png") -> uuid.UUID:
    r = await client.post(
        f"/api/pages/{page_id}/attachments", params={"filename": name}, content=PNG
    )
    assert r.status_code == 201, r.text
    return uuid.UUID(r.json()["id"])


async def lock(client: AsyncClient, page_id: object) -> None:
    page = (await client.get(f"/api/pages/{page_id}")).json()
    r = await client.put(
        f"/api/pages/{page_id}/ai-lock", json={"no_ai": True, "version": page["version"]}
    )
    assert r.status_code == 200, r.text


async def may_ai(session: AsyncSession, file_id: uuid.UUID) -> bool:
    row = (
        await session.execute(
            select(Attachment.no_ai, Page.no_ai)
            .join(Page, Page.id == Attachment.page_id)
            .where(Attachment.id == file_id)
        )
    ).one()
    return not any(row)


async def test_a_note_that_shows_a_loose_file_keeps_the_lock_of_its_page(vault: Vault) -> None:
    file = await vault.file("Geheim.png", PNG)
    row = await vault.session.get(Attachment, file.id)
    assert row is not None
    await lock(vault.wiki.moderator, row.page_id)
    assert not await may_ai(vault.session, file.id)
    editor = await vault.as_role("editor")  # may not lift a lock
    await editor.put("Offen.md", "![[Geheim.png]]")
    assert not await may_ai(vault.session, file.id)


async def test_a_locked_draft_locks_the_loose_files_it_shows(vault: Vault) -> None:
    file = await vault.file("Geheim.png", PNG)
    await vault.put("Entwurf.md", "---\nstatus: draft\nno_ai: true\n---\n![[Geheim.png]]")
    assert not await may_ai(vault.session, file.id)
    editor = await vault.as_role("editor")
    await editor.put("Offen.md", "![[Geheim.png]]")
    assert not await may_ai(vault.session, file.id)


async def test_a_file_of_a_locked_draft_shown_elsewhere_keeps_the_lock(vault: Vault) -> None:
    file = await vault.file("Geheim.png", PNG)
    draft = await vault.put("Entwurf.md", DRAFT + "x")
    row = await vault.session.get_one(Attachment, file.id, populate_existing=True)
    row.page_id = draft.id  # as before drafts stopped taking files
    await vault.session.flush()
    await lock(vault.wiki.moderator, draft.id)
    editor = await vault.as_role("editor")
    await editor.put("Offen.md", "![[Geheim.png]]")
    await vault.session.refresh(row)
    assert row.page_id != draft.id
    assert not await may_ai(vault.session, file.id)


async def test_a_draft_does_not_hide_a_file_everybody_sees(vault: Vault) -> None:
    await vault.file("Plan.png", PNG)
    viewer = await vault.as_role("viewer")
    assert "Plan.png" in await viewer.paths()
    editor = await vault.as_role("editor")
    await editor.put("Meins.md", "---\nstatus: draft\n---\n![[Plan.png]]")
    assert "Plan.png" in await viewer.paths()


async def test_a_note_taking_its_folders_place_keeps_the_folders_files(vault: Vault) -> None:
    moderator = vault.wiki.moderator
    folder = await publish(moderator, await new_page(moderator, vault.space_id, "Projekt"))
    child = await new_page(moderator, vault.space_id, "A", parent_id=folder["id"], content_md="a")
    await publish(moderator, child)
    await upload(moderator, folder["id"], "Vertrag.png")
    await vault.put("Notiz.md", "about the project")
    before = [path for path in await vault.paths() if path.endswith(".png")]
    assert len(before) == 1
    await vault.move("Notiz.md", "Projekt.md")
    assert [path for path in await vault.paths() if path.endswith(".png")] == before


async def test_trashing_a_page_leaves_the_picture_of_the_others(vault: Vault) -> None:
    await vault.file("Logo.png", PNG)
    first = await vault.put("Eins.md", "![[Logo.png]]")
    await vault.put("Zwei.md", "![[Logo.png]]")
    now = (await vault.show())["Eins.md"]
    r = await vault.wiki.moderator.post(
        f"/api/pages/{first.id}/trash", json={"version": now.version}
    )
    assert r.status_code == 204, r.text
    assert "Logo.png" in await vault.paths()


async def test_a_trashed_page_prefers_a_published_page_for_its_picture(vault: Vault) -> None:
    file = await vault.file("Logo.png", PNG)
    first = await vault.put("Eins.md", "![[Logo.png]]")
    await vault.put("Entwurf.md", DRAFT + "![[Logo.png]]")
    third = await vault.put("Zwei.md", "![[Logo.png]]")
    moderator = vault.wiki.moderator
    await lock(moderator, first.id)
    version = (await moderator.get(f"/api/pages/{first.id}")).json()["version"]
    r = await moderator.post(f"/api/pages/{first.id}/trash", json={"version": version})
    assert r.status_code == 204, r.text
    row = await vault.session.get_one(Attachment, file.id, populate_existing=True)
    assert row.page_id == third.id
    assert not await may_ai(vault.session, file.id)
    r = await moderator.post(f"/api/pages/{first.id}/restore")
    assert r.status_code == 200, r.text
    assert "![[Logo.png]]" in await vault.text("Eins.md")


async def test_a_file_name_windows_refuses_is_not_handed_to_every_vault(vault: Vault) -> None:
    """A Mac's `Was ist das?.png`: Obsidian on Windows and Android cannot create it."""
    await vault.file("Bilder/Was ist das?.png", PNG)
    assert not [path for path in await vault.paths() if set(path) & set(':*?"<>|')]


async def test_a_refused_name_comes_back_as_the_same_file(vault: Vault) -> None:
    file = await vault.file("Bilder/Was ist das?.png", PNG)
    await vault.put("N.md", "![[Was ist das?.png]] ![[Was ist das.png]]")
    assert await vault.paths() == ["Bilder/Was ist das.png", "N.md"]
    page = await vault.session.get_one(Page, (await vault.show())["N.md"].id)
    assert page.content_md.count(f"/api/attachments/{file.id}") == 2
    again = await vault.file("Bilder/Was ist das.png", PNG + b"1")
    assert again.id == file.id


async def test_two_files_whose_names_clean_to_one_both_stay(vault: Vault) -> None:
    await vault.file("a.png", PNG)
    await vault.file("a?.png", PNG + b"1")
    paths = await vault.paths()
    assert len(paths) == 2 and "a.png" in paths
    assert not [path for path in paths if set(path) & set(':*?"<>|')]
