"""Names a vault writes otherwise than the app: tags written alike, notes numbered beside
another; a note saved unchanged leaves them as they were."""

import json
from pathlib import Path

from app.modules.wiki.vault import names as vault_names
from tests.factories_vault import Vault, vault
from tests.factories_wiki import new_page, publish

__all__ = ["vault"]

SAMPLES = Path(__file__).parents[2] / "frontend/obsidian/names.samples.json"


def test_names_are_reckoned_as_the_plugin_and_the_page_do() -> None:
    """`frontend/obsidian/names.test.ts` holds those to the same samples."""
    samples = json.loads(SAMPLES.read_text())
    for title, stem in samples["stems"]:
        assert vault_names.stem_of(title) == stem, ascii(title)
    for path, fits in samples["files"]:
        assert vault_names.fitting(path) == fits, ascii(path)


async def test_saving_a_note_keeps_both_tags_a_vault_writes_alike(vault: Vault) -> None:
    moderator, space = vault.wiki.moderator, vault.space_id
    page = await publish(moderator, await new_page(moderator, space, "N", content_md="x"))
    ids = []
    for name in ("a b", "a-b"):
        r = await moderator.post(
            "/api/tags", json={"name": name, "color": "#64748b", "space_id": str(space)}
        )
        assert r.status_code == 201, r.text
        ids.append(r.json()["id"])
    version = (await moderator.get(f"/api/pages/{page['id']}")).json()["version"]
    r = await moderator.put(
        f"/api/pages/{page['id']}/tags", json={"tag_ids": ids, "version": version}
    )
    assert r.status_code == 200, r.text
    text = await vault.text("N.md")
    await vault.put("N.md", text + "more")
    tags = (await moderator.get(f"/api/pages/{page['id']}")).json()["tags"]
    names = {
        t["id"]: t["name"] for t in (await moderator.get("/api/tags?limit=100")).json()["items"]
    }
    assert {tag if tag in names.values() else names[tag] for tag in tags} == {"a b", "a-b"}


async def test_a_link_to_a_numbered_note_still_leads_there_after_a_save(vault: Vault) -> None:
    moderator, space = vault.wiki.moderator, vault.space_id
    await publish(moderator, await new_page(moderator, space, "Soll/Ist", content_md="c"))
    await publish(moderator, await new_page(moderator, space, "Soll Ist", content_md="d"))
    note = await new_page(moderator, space, "N", content_md="see [[Soll Ist]]")
    await publish(moderator, note)
    text = await vault.text("N.md")
    assert "[[Soll Ist 2|Soll Ist]]" in text
    await vault.put("N.md", text + " more")
    page = (await moderator.get(f"/api/pages/{note['id']}")).json()
    assert page["content_md"] == "see [[Soll Ist]] more"
