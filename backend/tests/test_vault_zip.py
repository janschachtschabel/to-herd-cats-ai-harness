"""A whole Obsidian vault as a ZIP: into a space and out again
(`wiki/vault/{importing,exporting}.py`, spec 2026-12-25-obsidian)."""

import io
import json
import re
import zipfile
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.spaces.models import Space
from app.modules.wiki import archive
from app.modules.wiki.models import Attachment, Page
from app.modules.wiki.vault.entries import is_vault
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import Wiki
from tests.test_vault_filetypes import SVG

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PDF = b"%PDF-1.7\n%\xe2\xe3\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"

VAULT: dict[str, bytes | str] = {
    ".obsidian/app.json": "{}",
    ".obsidian/plugins/calendar/main.js": "alert(1)",
    ".trash/Alt.md": "weg",
    "__MACOSX/._Start.md": b"\x00\x05",
    "Start.md": (
        "---\n"
        "aliases: [Anfang, Home]\n"
        "tags:\n  - projekt/alpha\n  - Übersicht\n"
        "created: 2026-01-02\n"
        "cssclasses: wide # bleibt\n"
        "---\n"
        "# Willkommen\n\n"
        "![[Logo.png|300]] und [[Projekt A|das Projekt]], siehe [[Projekt A#Ziele]].\n\n"
        "> [!note] Merke\n> Ein ==Text== %%geheim%% #wichtig\n\n"
        "Vertrag: [[Vertrag.pdf]] ![[Vertrag.pdf#page=3]]\n\n"
        "Ein Absatz. ^block-1\n\n"
        "```dataview\nLIST FROM [[Logo.png]] #kein-tag\n```\n"
    ),
    "Projekte/Projekt A.md": "## Ziele\n\n![Skizze](../Bilder/Neue%20Skizze.svg)\n\n[[Fehlt.png]]\n",
    "Projekte/Projekt A/Notiz 1.md": "Tief unten.\n",
    "Projekte/index.md": "Ein Index ist eine Notiz.\n",
    "Leer.md": "",
    "Bilder/Logo.png": PNG,
    "Bilder/Neue Skizze.svg": SVG,
    "Dokumente/Vertrag.pdf": PDF,
    "Dokumente/Lose.pdf": PDF + b"\n% lose\n",
}


def pack(files: dict[str, bytes | str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zipped:
        for name, content in files.items():
            zipped.writestr(name, content)
    return buffer.getvalue()


def unpack(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as zipped:
        return {name: zipped.read(name) for name in zipped.namelist()}


async def bring(client: AsyncClient, space: Space, files: dict[str, bytes | str]) -> dict[str, Any]:
    r = await client.post(f"/api/spaces/{space.id}/import", content=pack(files))
    assert r.status_code == 200, r.text
    return dict(r.json())


async def take(client: AsyncClient, space: Space) -> dict[str, bytes]:
    r = await client.get(f"/api/spaces/{space.id}/export", params={"format": "obsidian"})
    assert r.status_code == 200, r.text
    return unpack(r.content)


def visible(files: dict[str, Any]) -> dict[str, bytes]:
    """What Obsidian shows of an archive."""
    return {
        name: content.encode() if isinstance(content, str) else content
        for name, content in files.items()
        if not name.startswith((".", "__MACOSX"))
    }


async def pages(session: AsyncSession, space: Space) -> dict[str, Page]:
    rows = await session.scalars(
        select(Page).where(Page.space_id == space.id).execution_options(populate_existing=True)
    )
    return {page.title: page for page in rows}


async def files_of(session: AsyncSession, space: Space) -> dict[str, Attachment]:
    rows = await session.scalars(select(Attachment).where(Attachment.space_id == space.id))
    return {str(file.vault_path): file for file in rows}


@pytest.fixture
async def other(make_space: MakeSpace) -> Space:
    return await make_space("team", "Zweiter Bereich")


async def test_a_vault_arrives_whole(wiki: Wiki, session: AsyncSession) -> None:
    result = await bring(wiki.admin, wiki.space, VAULT)
    assert result["skipped"] == []
    assert result["attachments"] == 4
    made = await pages(session, wiki.space)
    assert {"Start", "Projekte", "Projekt A", "Notiz 1", "index", "Leer"} <= set(made)
    assert made["Notiz 1"].path == "projekte/projekt-a/notiz-1"
    assert made["index"].parent_id == made["Projekte"].id
    start = made["Start"]
    assert (
        start.properties
        == "aliases: [Anfang, Home]\ncreated: 2026-01-02\ncssclasses: wide # bleibt"
    )
    files = await files_of(session, wiki.space)
    logo, contract = files["Bilder/Logo.png"], files["Dokumente/Vertrag.pdf"]
    assert f"![300](/api/attachments/{logo.id}) und [[Projekt A|das Projekt]]" in start.content_md
    assert f"[Vertrag.pdf](/api/attachments/{contract.id})" in start.content_md
    assert "LIST FROM [[Logo.png]] #kein-tag" in start.content_md
    assert "[[Fehlt.png]]" in made["Projekt A"].content_md
    assert (logo.page_id, contract.page_id) == (start.id, start.id)
    assert files["Bilder/Neue Skizze.svg"].page_id == made["Projekt A"].id
    loose = files["Dokumente/Lose.pdf"].page_id
    assert loose not in {start.id, made["Projekt A"].id}
    tags = (await wiki.admin.get("/api/tags", params={"limit": 100})).json()["items"]
    assert {"projekt/alpha", "Übersicht", "wichtig"} <= {tag["name"] for tag in tags}
    assert "kein-tag" not in {tag["name"] for tag in tags}


async def test_a_vault_comes_back_as_it_went_in(wiki: Wiki, other: Space) -> None:
    await bring(wiki.admin, wiki.space, VAULT)
    out = visible(await take(wiki.admin, wiki.space))
    want = visible(VAULT)
    assert sorted(out) == sorted(want)
    for name in want:
        if name not in ("Start.md", "Projekte/Projekt A.md"):
            assert out[name] == want[name], name
    start = out["Start.md"].decode()
    assert start.partition("---\n# Will")[2] == str(VAULT["Start.md"]).partition("---\n# Will")[2]
    # Written as a link of the vault, found by its name.
    assert "![[Neue Skizze.svg|Skizze]]" in out["Projekte/Projekt A.md"].decode()
    again = await bring(wiki.admin, other, dict(out))
    assert again["skipped"] == []
    assert visible(await take(wiki.admin, other)) == out


async def test_a_second_import_adds_only_what_is_missing(wiki: Wiki, session: AsyncSession) -> None:
    await bring(wiki.admin, wiki.space, {".obsidian/app.json": "{}", "Team/A.md": "alt"})
    more = {
        ".obsidian/app.json": "{}",
        "Team/A.md": "neu",
        "Team.md": "über das Team",
        "Team/B.md": "![[Logo.png]]",
        "Logo.png": PNG,
    }
    result = await bring(wiki.admin, wiki.space, more)
    assert result["skipped"] == [{"path": "Team/A.md", "reason": "exists"}]
    made = await pages(session, wiki.space)
    assert (made["A"].content_md, made["Team"].content_md) == ("alt", "über das Team")
    assert made["B"].parent_id == made["A"].parent_id == made["Team"].id
    third = await bring(wiki.admin, wiki.space, more)
    assert {entry["reason"] for entry in third["skipped"]} == {"exists"}
    assert (third["created"], third["attachments"]) == (0, 0)


async def test_a_vault_inside_a_folder_and_from_a_mac(wiki: Wiki, session: AsyncSession) -> None:
    """Zipping the folder itself puts its name before every path; the Finder writes names
    as UTF-8 without saying so, and takes umlauts apart."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zipped:
        zipped.writestr("Mein Vault/.obsidian/app.json", "{}")
        zipped.writestr("Mein Vault/U\u0308ber uns.md", "[[Größe]]")
        zipped.writestr("Mein Vault/Größe.md", "x")
    raw = bytearray(buffer.getvalue())
    for sign, at in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):  # the UTF-8 flag off
        for found in re.finditer(re.escape(sign), bytes(raw)):
            raw[found.start() + at + 1] &= ~0x08
    r = await wiki.admin.post(f"/api/spaces/{wiki.space.id}/import", content=bytes(raw))
    assert r.json()["skipped"] == [], r.text
    assert set(await pages(session, wiki.space)) == {"Über uns", "Größe"}


async def test_what_cannot_come_is_named(wiki: Wiki, session: AsyncSession) -> None:
    result = await bring(
        wiki.admin,
        wiki.space,
        {
            ".obsidian/app.json": "{}",
            "Gut.md": "![[Programm.exe]]",
            "GUT.md": "zweimal",
            "Kaputt.md": b"\xff\xfe\x00",
            "Riese.md": "x" * 200_001,
            "/".join(["t"] * 17) + ".md": "tief",
            "Programm.exe": b"MZ\x90\x00" + b"\x00" * 64,
        },
    )
    assert {entry["path"]: entry["reason"] for entry in result["skipped"]} == {
        "GUT.md": "duplicate",
        "Kaputt.md": "invalid_text",
        "Riese.md": "too_large",
        "/".join(["t"] * 17) + ".md": "too_deep",
        "Programm.exe": "type_not_allowed",
    }
    assert set(await pages(session, wiki.space)) == {"Gut"}


async def test_locks_and_drafts_travel(wiki: Wiki, session: AsyncSession, other: Space) -> None:
    files: dict[str, bytes | str] = {
        ".obsidian/app.json": "{}",
        "Geheim.md": "---\nno_ai: true\n---\n![[Logo.png]]",
        "Entwurf.md": "---\nstatus: draft\n---\nnoch nicht",
        "Offen.md": "![[Plan.pdf]]",
        "Logo.png": PNG,
        "Plan.pdf": PDF,
    }
    result = await bring(wiki.admin, wiki.space, files)
    assert result["locked"] == 2  # the note and the picture only it shows
    (await files_of(session, wiki.space))["Plan.pdf"].no_ai = True
    await session.flush()
    await bring(wiki.admin, other, dict(await take(wiki.admin, wiki.space)))
    made = await pages(session, other)
    assert (made["Geheim"].no_ai, made["Offen"].no_ai) == (True, False)
    assert (made["Entwurf"].status, made["Offen"].status) == ("draft", "published")
    assert {p: f.no_ai for p, f in (await files_of(session, other)).items()} == {
        "Logo.png": True,
        "Plan.pdf": True,
    }


async def test_a_space_closed_to_ai_leaves_locked(
    wiki: Wiki, session: AsyncSession, other: Space
) -> None:
    await bring(wiki.admin, wiki.space, {".obsidian/a": "", "A.md": "![[x.png]]", "x.png": PNG})
    wiki.space.ai_policy = "none"
    await session.flush()
    out = await take(wiki.admin, wiki.space)
    assert out["A.md"].decode().startswith("---\nno_ai: true\n---\n")
    await bring(wiki.admin, other, dict(out))
    assert (await files_of(session, other))["x.png"].no_ai


async def test_in_doubt_files_arrive_locked(wiki: Wiki, session: AsyncSession) -> None:
    """The list of locked files cannot be read, or a locked note is left out."""
    broken = {".obsidian/to-herd-cats.json": "{", "A.md": "![[x.png]]", "x.png": PNG}
    await bring(wiki.admin, wiki.space, broken)
    late = {
        ".obsidian/app.json": "{}",
        "B.md": b"---\nno_ai: true\n---\n![[y.png]] \xff",
        "y.png": PNG + b"y",
    }
    await bring(wiki.admin, wiki.space, late)
    files = await files_of(session, wiki.space)
    assert files["x.png"].no_ai and files["y.png"].no_ai


async def test_the_order_of_pages_travels(wiki: Wiki, session: AsyncSession, other: Space) -> None:
    for title in ("Zuerst", "Mitte", "Anfang"):
        body = {"parent_id": None, "title": title, "content_md": "x"}
        r = await wiki.admin.post(f"/api/spaces/{wiki.space.id}/pages", json=body)
        assert r.status_code == 201, r.text
    await bring(wiki.admin, other, dict(await take(wiki.admin, wiki.space)))
    made = sorted((await pages(session, other)).values(), key=lambda p: p.sort_order)
    assert [page.title for page in made] == ["Zuerst", "Mitte", "Anfang"]


async def test_which_archives_are_a_vault(wiki: Wiki, session: AsyncSession) -> None:
    """Without `.obsidian`: links or names only Obsidian writes; an archive of our own is
    none, though its pages may link so."""
    cases: list[tuple[dict[str, bytes | str], bool]] = [
        ({"a.md": "[[b]]", "b.md": "x"}, True),
        ({"Meine Notiz.md": "x"}, True),
        ({"a.md": "# Titel\n", "docs/index.md": "x"}, False),
        ({"a.md": "```sh\nif [[ -f x ]]; then\n```\n"}, False),
        ({"a.md": '---\ntitle: "A"\nstatus: published\ntags: []\n---\n[[b]]'}, False),
        ({"_attachments/manifest.json": "{}", "a b.md": "[[b]]"}, False),
    ]
    for files, expected in cases:
        with archive.open_archive(io.BytesIO(pack(files))) as zipped:
            assert is_vault(zipped) is expected, files


async def test_readers_get_what_they_see(wiki: Wiki) -> None:
    await bring(
        wiki.admin,
        wiki.space,
        {".obsidian/a": "", "A.md": "x", "B.md": "---\nstatus: draft\n---\ny"},
    )
    assert sorted(visible(await take(wiki.viewer, wiki.space))) == ["A.md"]
    marker = json.loads((await take(wiki.viewer, wiki.space))[".obsidian/to-herd-cats.json"])
    assert "B" not in marker["order"]
    r = await wiki.outsider.get(f"/api/spaces/{wiki.space.id}/export?format=obsidian")
    assert r.status_code == 404
