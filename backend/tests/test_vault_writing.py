"""A space as an Obsidian vault: what each write of the sync does to pages and files
(spec 2026-12-25-obsidian, „Eine Sicht Bereich als Vault“)."""

import pytest
from sqlalchemy import select

from app.core.errors import AppError
from app.modules.tags.models import Tag
from app.modules.wiki.models import Attachment, Page, PageStatus, PageVersion
from tests.factories_vault import Vault, vault
from tests.factories_wiki import new_page

__all__ = ["vault"]

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PNG2 = b"\x89PNG\r\n\x1a\n" + b"\x01" * 80


async def _page(vault: Vault, path: str) -> Page:
    entry = (await vault.show())[path]
    page = await vault.session.get(Page, entry.id, populate_existing=True)
    assert page is not None
    return page


async def _refused(call, code: str) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(AppError) as refused:
        await call
    assert refused.value.code == code


async def test_a_note_makes_its_folders_and_comes_back_as_written(vault: Vault) -> None:
    text = '---\ntitle: "Was ist das?"\ntags:\n  - neu\nautor: Ada\n---\n# Hallo\n#projekt/a\n'
    entry = await vault.put("Team/Regeln/Was ist das.md", text)
    assert (entry.path, entry.kind) == ("Team/Regeln/Was ist das.md", "note")
    assert await vault.paths() == ["Team/Regeln/Was ist das.md"]
    page = await _page(vault, entry.path)
    assert (page.title, page.status, page.properties) == (
        "Was ist das?",
        PageStatus.PUBLISHED,
        "autor: Ada",
    )
    assert page.content_md == "# Hallo\n#projekt/a\n"
    assert page.path == "team/regeln/was-ist-das"
    assert await vault.text(entry.path) == text
    tags = set(await vault.session.scalars(select(Tag.name)))
    assert tags == {"neu", "projekt/a"}


async def test_an_unchanged_note_stays_at_its_version(vault: Vault) -> None:
    text = "---\ntags:\n  - a\nx: 1\n---\nText [[Andere]]\n"
    first = await vault.put("Notiz.md", text)
    assert (await vault.put("Notiz.md", text)).version == first.version
    changed = await vault.put("Notiz.md", text + "mehr\n")
    assert changed.version > first.version


async def test_a_stale_version_is_a_conflict(vault: Vault) -> None:
    entry = await vault.put("Notiz.md", "eins")
    await vault.put("Notiz.md", "zwei")
    for call in (
        vault.writer.put_note("Notiz.md", "drei", entry.id, entry.version),
        vault.writer.move_note(entry.id, "Neu.md", entry.version),
        vault.writer.delete_note(entry.id, entry.version),
    ):
        await _refused(call, "page.version_conflict")


async def test_a_name_that_is_there_is_not_written_over(vault: Vault) -> None:
    await vault.put("Notiz.md", "eins")
    await _refused(vault.writer.put_note("NOTIZ.md", "zwei", None, None), "vault.path_taken")
    other = await vault.put("Andere.md", "x")
    await _refused(vault.writer.move_note(other.id, "notiz.md", other.version), "vault.path_taken")
    await vault.put("U\u0308ber.md", "aus macOS")
    assert "\u00dcber.md" in await vault.paths()


@pytest.mark.parametrize(
    "path", ["", "/a.md", "../a.md", ".obsidian/a.md", "a/.trash/b.md", "a\x00.md", "a.txt", ".md"]
)
async def test_paths_outside_the_vault_are_refused(vault: Vault, path: str) -> None:
    await _refused(vault.writer.put_note(path, "x", None, None), "vault.path_invalid")


async def test_the_text_of_a_folder_is_a_note_beside_it(vault: Vault) -> None:
    child = await vault.put("Team/A.md", "a")
    folder = await vault.put("Team.md", "Über uns")
    assert await vault.paths() == ["Team.md", "Team/A.md"]
    page = await vault.session.get(Page, child.id)
    assert page is not None and page.parent_id == folder.id


async def test_renaming_keeps_the_page(vault: Vault) -> None:
    entry = await vault.put("Alt.md", "text")
    moved = await vault.move("Alt.md", "Archiv/Neu.md")
    assert (moved.id, moved.path) == (entry.id, "Archiv/Neu.md")
    page = await _page(vault, "Archiv/Neu.md")
    assert page.title == "Neu"
    assert (await vault.move("Archiv/Neu.md", "Archiv/NEU.md")).path == "Archiv/NEU.md"


async def test_moving_a_note_leaves_the_notes_of_its_folder(vault: Vault) -> None:
    child = await vault.put("Team/A.md", "a")
    team = await vault.put("Team.md", "t")
    await vault.move("Team.md", "Archiv/Team.md")
    assert await vault.paths() == ["Archiv/Team.md", "Team/A.md"]
    await vault.move("Team/A.md", "Archiv/Team/A.md")
    assert await vault.paths() == ["Archiv/Team.md", "Archiv/Team/A.md"]
    page = await vault.session.get(Page, child.id, populate_existing=True)
    assert page is not None and page.parent_id == team.id
    left = await vault.session.scalar(
        select(Page).where(Page.title == "Team", Page.id != team.id, Page.trashed_at.is_(None))
    )
    assert left is None  # the empty folder went with its last note


async def test_a_folder_moved_from_below_ends_up_whole(vault: Vault) -> None:
    await vault.put("Team/A.md", "a")
    team = await vault.put("Team.md", "t")
    await vault.move("Team/A.md", "Neu/A.md")
    assert (await vault.move("Team.md", "Neu.md")).id == team.id
    assert await vault.paths() == ["Neu.md", "Neu/A.md"]


async def test_deleting_a_note_keeps_what_its_folder_holds(vault: Vault) -> None:
    team = await vault.put("Team.md", "wichtig")
    await vault.put("Team/A.md", "a")
    await vault.delete("Team.md")
    assert await vault.paths() == ["Team/A.md"]
    page = await vault.session.get(Page, team.id, populate_existing=True)
    assert page is not None and page.trashed_at is not None and page.content_md == "wichtig"
    await vault.delete("Team/A.md")
    assert await vault.paths() == []


async def test_an_editor_may_not_delete(vault: Vault) -> None:
    editor = await vault.as_role("editor")
    await editor.put("Team/A.md", "a")
    entry = (await editor.show())["Team/A.md"]
    await _refused(editor.writer.delete_note(entry.id, entry.version), "auth.permission_denied")
    await editor.move("Team/A.md", "A.md")
    assert await editor.paths() == ["A.md"]


async def test_a_reader_changes_nothing(vault: Vault) -> None:
    entry = await vault.put("Notiz.md", "eins")
    viewer = await vault.as_role("viewer")
    assert await viewer.paths() == ["Notiz.md"]
    await _refused(
        viewer.writer.put_note("Notiz.md", "zwei", entry.id, entry.version),
        "auth.permission_denied",
    )
    await _refused(viewer.writer.put_note("Neu.md", "x", None, None), "auth.permission_denied")
    await _refused(viewer.file("a.png", PNG), "auth.permission_denied")


async def test_drafts_are_marked_and_published_by_taking_the_mark_away(vault: Vault) -> None:
    await vault.put("Entwurf.md", "---\nstatus: draft\n---\nx")
    page = await _page(vault, "Entwurf.md")
    assert page.status == PageStatus.DRAFT
    assert await (await vault.as_role("viewer")).paths() == []
    assert await vault.text("Entwurf.md") == "---\nstatus: draft\n---\nx"
    await vault.put("Entwurf.md", "x")
    assert (await _page(vault, "Entwurf.md")).status == PageStatus.PUBLISHED
    own = "---\nstatus: draft\n---\nx"
    await vault.put("Entwurf.md", own)  # nothing goes back to a draft: the word stays
    assert (await _page(vault, "Entwurf.md")).status == PageStatus.PUBLISHED
    assert await vault.text("Entwurf.md") == own


async def test_the_lock_for_ai_is_only_ever_set(vault: Vault) -> None:
    await vault.put("Geheim.md", "x")
    await vault.put("Geheim.md", "---\nno_ai: true\n---\nx")
    await vault.put("Geheim.md", "y")
    assert (await _page(vault, "Geheim.md")).no_ai
    assert await vault.text("Geheim.md") == "---\nno_ai: true\n---\ny"


async def test_tags_an_editor_may_not_make_stay_in_the_properties(vault: Vault) -> None:
    editor = await vault.as_role("editor")
    text = "---\ntags:\n  - fremd\n---\n#auch"
    await editor.put("Notiz.md", text)
    assert await editor.text("Notiz.md") == text
    assert (await vault.session.scalars(select(Tag))).all() == []
    await vault.put("Notiz.md", text)
    assert (await _page(vault, "Notiz.md")).properties == ""
    assert await vault.text("Notiz.md") == text


async def test_the_apps_pages_as_notes(vault: Vault) -> None:
    client = vault.wiki.moderator
    space = vault.wiki.space_id
    parent = await new_page(client, space, "Was? Wie?", content_md="[[Zwei: B]] und [[Drei]]")
    await new_page(client, space, "Zwei: B", parent_id=parent["id"], content_md="b")
    await new_page(client, space, "Drei")
    await new_page(client, space, "drei", content_md="die andere")
    assert await vault.paths() == ["Drei.md", "Was Wie.md", "Was Wie/Zwei B.md", "drei 2.md"]
    assert await vault.text("Was Wie.md") == (
        '---\ntitle: "Was? Wie?"\nstatus: draft\n---\n[[Zwei B|Zwei: B]] und [[Drei]]'
    )
    numbered = await vault.text("drei 2.md")
    await vault.put("drei 2.md", numbered + "!")
    assert (await _page(vault, "drei 2.md")).title == "drei"


async def test_files_go_with_the_note_that_shows_them(vault: Vault) -> None:
    await vault.file("Bilder/Plan.png", PNG)
    assert await vault.paths() == ["Bilder/Plan.png"]  # the page for loose files is no note
    text = "---\nno_ai: true\n---\n![[Plan.png|300]]"
    await vault.put("Notiz.md", text)
    page = await _page(vault, "Notiz.md")
    attachment = await vault.session.scalar(select(Attachment))
    assert attachment is not None
    assert (attachment.page_id, attachment.no_ai) == (page.id, True)
    assert page.content_md == f"![300](/api/attachments/{attachment.id})"
    assert await vault.text("Notiz.md") == text


async def test_a_files_new_content_and_place_keep_its_links(vault: Vault) -> None:
    first = await vault.file("Plan.png", PNG)
    await vault.put("Notiz.md", "![[Plan.png]]")
    second = await vault.file("Plan.png", PNG2)
    assert (second.id, second.size) == (first.id, len(PNG2))
    assert second.version > first.version and second.sha256 != first.sha256
    moved = await vault.move("Plan.png", "Bilder/Karte.png")
    assert (moved.id, moved.path) == (first.id, "Bilder/Karte.png")
    # The words shown stay; Obsidian changes the links of a file it renames by itself.
    assert await vault.text("Notiz.md") == "![[Karte.png|Plan.png]]"
    stale = vault.writer.delete_file(first.id, first.version)
    await _refused(stale, "attachment.version_conflict")
    await vault.delete("Bilder/Karte.png")
    assert await vault.paths() == ["Notiz.md"]


async def test_deleting_a_note_leaves_its_files_in_the_vault(vault: Vault) -> None:
    await vault.file("Plan.png", PNG)
    await vault.put("Notiz.md", "---\nno_ai: true\n---\n![[Plan.png]]")
    await vault.delete("Notiz.md")
    assert await vault.paths() == ["Plan.png"]
    attachment = await vault.session.scalar(select(Attachment))
    assert attachment is not None and attachment.no_ai


async def test_files_from_the_app_have_a_place(vault: Vault) -> None:
    page = await new_page(vault.wiki.moderator, vault.wiki.space_id, "Handbuch", content_md="x")
    for name, data in (("plan.png", PNG), ("plan.png", PNG2), ("lies.md", b"# x")):
        r = await vault.wiki.moderator.post(
            f"/api/pages/{page['id']}/attachments", params={"filename": name}, content=data
        )
        assert r.status_code == 201, r.text
    assert await vault.paths() == [
        "Handbuch.md",
        "_attachments/Handbuch/lies.md.txt",
        "_attachments/Handbuch/plan 2.png",
        "_attachments/Handbuch/plan.png",
    ]


async def test_the_state_changes_with_anything_a_vault_shows(vault: Vault) -> None:
    states = [(await vault.tree()).state()]
    for act in (
        vault.put("A.md", "a"),
        vault.put("A.md", "b"),
        vault.move("A.md", "B.md"),
        vault.file("a.png", PNG),
        vault.delete("B.md"),
    ):
        await act
        states.append((await vault.tree()).state())
    assert len(set(states)) == len(states)
    assert (await vault.tree()).state() == states[-1]


async def test_saves_of_one_sitting_are_one_version(vault: Vault) -> None:
    for text in ("eins", "zwei", "drei"):
        await vault.put("Notiz.md", text)
    versions = (await vault.session.scalars(select(PageVersion))).all()
    assert [v.content_md for v in versions] == ["drei"]


async def test_too_deep_and_too_large_are_refused(vault: Vault) -> None:
    await _refused(vault.put("/".join("abcdefghijklmnopq") + ".md", "x"), "page.too_deep")
    await _refused(vault.put("Gross.md", "x" * 200_001), "vault.note_too_large")
    await _refused(vault.put("Null.md", "a\x00b"), "vault.note_invalid")
