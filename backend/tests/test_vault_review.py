"""What the review of the Obsidian integration found: YAML that breaks its reader, texts
that lost something on their way, and who holds the files of a draft."""

import io
import time
import zipfile

import pytest

from app.modules.audit.recorder import record_system
from app.modules.wiki.models import PageStatus
from app.modules.wiki.service import PageService
from app.modules.wiki.vault import names, notes
from app.modules.wiki.vault.importing import VaultImport
from tests.factories_obsidian import Connected, code_of, connected
from tests.factories_vault import Vault, vault

__all__ = ["connected", "vault"]

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
DRAFT = "---\nstatus: draft\n---\n"
UNREADABLE = [
    "!!bool offen",
    "!!int ''",
    "!!float ''",
    "!!timestamp foo",
    "2026-02-30",
    "0x" + "f" * 4000,
]


@pytest.mark.parametrize("value", UNREADABLE)
def test_yaml_no_reader_takes_stays_text(value: str) -> None:
    text = f"---\ntags: {value}\nstand: {value}\n---\nx"
    assert notes.write_note(notes.read_note(text, "N")) == text
    shown = notes.listed(f"stand: {value}")
    assert shown is None or shown[0][0] == "stand"


async def test_a_page_with_unreadable_properties_opens(connected: Connected) -> None:
    text = "---\ntags: !!bool offen\nstand: !!int ''\n---\nx"
    made = await connected.plugin.note("N.md", text)
    assert (await connected.person.get(f"/api/pages/{made['id']}")).status_code == 200


@pytest.mark.parametrize(
    "front",
    [
        "tags: a\n" + "\n" * 40_000 + "b: 1",
        "tags: [" + "a," * 100_000 + "]",
        "a" + " " * 40_000 + "b",
        "tags: a\n" + " " * 40_000 + "b",
    ],
)
def test_long_properties_are_read_in_a_moment(front: str) -> None:
    began = time.perf_counter()
    notes.read_note(f"---\nx: 1\n{front}\n---\nText", "N")
    assert time.perf_counter() - began < 0.5


def test_two_names_only_a_dictionary_takes_for_one_stay_two() -> None:
    assert names.key("Ma\u00dfe.md") != names.key("Masse.md")
    assert names.key("STRASSE.md") == names.key("Strasse.md")


def test_a_title_like_the_file_name_stays_written() -> None:
    text = "---\ntitle: Plan\nautor: Ada\n---\nx"
    assert notes.write_note(notes.read_note(text, "Plan")) == text


async def test_a_numbered_note_says_its_title(vault: Vault) -> None:
    pages = PageService(vault.session)
    for text in ("a", "b"):
        await pages.create(vault.actor, vault.space_id, None, "Notiz", text, publish=True)
    text = await vault.text("Notiz 2.md")
    assert text == '---\ntitle: "Notiz"\n---\nb'
    await vault.put("Notiz 2.md", text + "c")
    assert sorted(p.title for p in (await vault.tree()).pages.values()) == ["Notiz", "Notiz"]


async def test_a_numbered_note_without_the_first_keeps_its_name(vault: Vault) -> None:
    assert (await vault.put("Notiz 2.md", "---\ntitle: Notiz\n---\nb")).path == "Notiz 2.md"
    await vault.put("Notiz.md", "a")
    assert await vault.paths() == ["Notiz 2.md", "Notiz.md"]


@pytest.mark.parametrize(
    "text",
    [
        '![Alt](a.png "Bildunterschrift")\n',
        '[Datei](Ordner/b%20c.pdf "Hinweis")\n',
        "Wahl A | B, siehe [[Plan|unser Plan]].\n",
        "| a |\n|---|\n| [[Plan\\|unser Plan]] |\n",
    ],
)
async def test_links_come_back_as_written(vault: Vault, text: str) -> None:
    await vault.file("a.png", PNG)
    await vault.file("Ordner/b c.pdf", b"%PDF-1.4\n%%EOF\n")
    await vault.put("Plan.md", "p")
    await vault.put("N.md", text)
    assert await vault.text("N.md") == text


async def test_a_name_too_long_for_a_title_is_cut(vault: Vault) -> None:
    await vault.put("N.md", "x")
    moved = await vault.move("N.md", "a" * 230 + ".md")
    assert moved.path == "a" * 200 + ".md"


async def test_the_folder_a_draft_leaves_tells_nobody_its_title(vault: Vault) -> None:
    await vault.put("Geheim.md", DRAFT + "x")
    await vault.put("Geheim/Anlage.md", DRAFT + "y")
    await vault.delete("Geheim.md")
    assert not (await (await vault.as_role("viewer")).tree()).pages
    assert "Geheim/Anlage.md" in await vault.paths()


async def test_a_draft_leaves_a_picture_others_show(vault: Vault) -> None:
    await vault.file("d.png", PNG)
    await vault.put("P.md", "![[d.png]]")
    await vault.file("e.png", PNG + b"1")
    await vault.put("D.md", DRAFT + "![[e.png]]")
    await vault.put("Q.md", "![[e.png]]")  # held by the draft until now
    assert "e.png" in await (await vault.as_role("viewer")).paths()
    await vault.delete("D.md")
    assert await vault.paths() == ["P.md", "Q.md", "d.png", "e.png"]


async def test_a_picture_goes_from_a_deleted_draft_to_the_next(vault: Vault) -> None:
    await vault.file("d.png", PNG)
    await vault.put("D.md", DRAFT + "![[d.png]]")
    await vault.put("E.md", DRAFT + "![[d.png]]")
    await vault.delete("D.md")
    tree = await vault.tree()
    assert await vault.paths() == ["E.md", "d.png"]
    assert {tree.pages[f.page_id].status for f in tree.files.values()} == {PageStatus.DRAFT}


async def test_a_numbered_title_is_kept_where_it_is_not_taken_over(vault: Vault) -> None:
    text = "---\ntitle: Notiz\n---\nb"
    await vault.put("Notiz 2.md", text)
    assert await vault.text("Notiz 2.md") == text
    await vault.put("Notiz.md", "a")
    await vault.put("Notiz 2.md", text + "c")
    assert await vault.text("Notiz 2.md") == text + "c"
    assert await vault.text("Notiz.md") == "a"


async def test_an_imported_picture_belongs_to_a_note_others_see(vault: Vault) -> None:
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as made:
        made.writestr(".obsidian/app.json", "{}")
        made.writestr("A.md", DRAFT + "![[e.png]]")
        made.writestr("B.md", "![[e.png]]")
        made.writestr("e.png", PNG)
    raw.seek(0)
    admin = await vault.as_role("admin")
    with zipfile.ZipFile(raw) as zipped:
        await VaultImport(
            admin.session, admin.actor, admin.space_id, session_key="obsidian:test"
        ).run(zipped)
    assert "e.png" in await (await vault.as_role("viewer")).paths()


async def test_the_vault_names_the_last_restore(connected: Connected, vault: Vault) -> None:
    plugin, org_id = connected.plugin, connected.space.org_id
    assert (await plugin.call("GET")).json()["restored"] is None
    seen = set()
    for _ in range(2):
        await record_system(vault.session, org_id, "backup.restored", "organization", org_id, {})
        await vault.session.flush()
        seen.add((await plugin.call("GET")).json()["restored"])
    assert len(seen) == 2 and None not in seen


async def test_a_text_written_another_way_is_the_same(connected: Connected) -> None:
    plugin = connected.plugin
    await plugin.file("Team/a.png", PNG)
    text = "---\ntags:\n  - projekt\n  - plan\nx: 1\n---\n![[a.png]] #plan\n"
    made = await plugin.note("N.md", text)

    async def same(text: str, version: int = made["version"]) -> object:
        body = {"text": text, "version": version}
        r = await plugin.call("POST", f"/notes/{made['id']}/compare", json=body)
        return r.json()["same"] if r.status_code == 200 else code_of(r)

    assert await same("---\nx: 1\ntags: [Projekt]\n---\r\n![[Team/a.png]] #plan\n") is True
    assert await same("---\nx: 1\ntags: [anders]\n---\n![[a.png]] #plan\n") is False
    assert await same("---\ntags: [projekt, plan]\nx: 2\n---\n![[a.png]] #plan\n") is False
    assert (
        await same("---\ntags: [projekt, plan]\nx: 1\nno_ai: true\n---\n![[a.png]] #plan\n")
        is False
    )
    assert await same("Text\n", version=99) == (409, "page.version_conflict")


async def test_a_numbered_note_is_imported_after_the_one_it_follows(vault: Vault) -> None:
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as made:
        made.writestr(".obsidian/app.json", "{}")
        made.writestr("Notiz 2.md", "---\ntitle: Notiz\n---\nb")
        made.writestr("Notiz.md", "a")
    raw.seek(0)
    admin = await vault.as_role("admin")
    with zipfile.ZipFile(raw) as zipped:
        await VaultImport(
            admin.session, admin.actor, admin.space_id, session_key="obsidian:test"
        ).run(zipped)
    assert sorted(p.title for p in (await vault.tree()).pages.values()) == ["Notiz", "Notiz"]
