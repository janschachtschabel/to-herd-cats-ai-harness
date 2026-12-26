"""A space made in the app, out as a vault and into another space: the same pages, files,
locks and drafts, and the same archive once more."""

import json
import re
import uuid
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.spaces.models import Space
from app.modules.wiki.models import Attachment, Page
from app.modules.wiki.vault import marker
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import Wiki, new_page, publish
from tests.test_vault_files import lock, may_ai, upload
from tests.test_vault_zip import PNG, bring, files_of, other, pages, take

__all__ = ["other"]

LONG = "Ä" * 199


async def shape(session: AsyncSession, space: Space) -> dict[str, tuple[Any, ...]]:
    rows = list(
        await session.scalars(
            select(Page).where(Page.space_id == space.id).execution_options(populate_existing=True)
        )
    )
    by = {p.id: p for p in rows}
    files = {
        str(a.id): a.filename
        for a in await session.scalars(select(Attachment).where(Attachment.space_id == space.id))
    }

    def where(p: Page) -> str:
        return (where(by[p.parent_id]) + " / " if p.parent_id else "") + p.title

    def text(p: Page) -> str:
        return re.sub(
            r"/api/attachments/([0-9a-f-]{36})",
            lambda m: "FILE:" + files.get(m[1], "?"),
            p.content_md,
        )

    out: dict[str, tuple[Any, ...]] = {}
    order: dict[str, list[str]] = {}
    for p in sorted(rows, key=lambda p: (p.sort_order, p.id)):
        name = where(p)
        while name in out:
            name += "#"
        out[name] = (p.status, p.no_ai, p.properties, text(p))
        order.setdefault(where(by[p.parent_id]) if p.parent_id else "", []).append(name)
    return out | {f"{parent} >": tuple(names) for parent, names in order.items()}


async def test_a_space_comes_out_and_back_the_same(
    wiki: Wiki, session: AsyncSession, other: Space, make_space: MakeSpace
) -> None:
    c, s = wiki.moderator, wiki.space.id

    async def make(title: str, text: str = "", parent: Any = None, pub: bool = True) -> Any:
        page = await new_page(c, s, title, content_md=text, parent_id=parent and parent["id"])
        return await publish(c, page) if pub else page

    top = await make("Projekt", "Oben [[Was ist: das?]] und [[Leer]] [[Doppelt]]")
    await make("Was ist: das?", "Frage\n\nmit CRLF  \nund `code`", top)
    await make("Doppelt", "eins", top)
    await make("Doppelt", "zwei", top)
    await make("Leer")
    await make("Entwurf", "", None, False)
    await make(LONG, "lang")
    await make(LONG + "B", "auch lang")
    await make("a/b", "Schrägstrich")
    await make("a b", "Leerzeichen")
    await make("C#", "[[a/b|x]] [[a b]] [[C#]]")
    await make(".punkt", "p")
    await make("CON", "Windows")
    await make("Ende.", "dot")
    await make("Regel", "---\n\nmit Linie\n\n---\nx: y")
    await make("Tabelle", "| a | b |\n|---|---|\n| [[a b\\|x]] | ![[y]] |\n")
    await make("Raum", "\n\n  vorn und hinten  \n\n")
    f = await make("Folder")
    await make("Sub", "s", f)
    pic = await make("Bild", "x")
    ids = []
    for _ in range(2):
        r = await c.post(
            f"/api/pages/{pic['id']}/attachments",
            params={"filename": "gleich.png"},
            content=PNG,
        )
        ids.append(uuid.UUID(r.json()["id"]))
    v = (await c.get(f"/api/pages/{pic['id']}")).json()
    body = {
        "version": v["version"],
        "title": "Bild",
        "content_md": f"![Alt \\[x\\]](/api/attachments/{ids[0]})\n[Text](/api/attachments/{ids[1]})"
        f'\n![q](/api/attachments/{ids[1]} "titel")',
    }
    r = await c.patch(f"/api/pages/{pic['id']}", json=body)
    assert r.status_code == 200, r.text
    before = await shape(session, wiki.space)
    out = await take(wiki.admin, wiki.space)
    result = await bring(wiki.admin, other, dict(out))
    after = await shape(session, other)
    assert result["skipped"] == []
    numbered = before["Bild"][3].replace("[Text](FILE:gleich.", "[Text](FILE:gleich 2.")
    numbered = numbered.replace("![q](FILE:gleich.", "![q](FILE:gleich 2.")
    before["Bild"] = (*before["Bild"][:3], numbered)  # two files of one name are numbered
    assert after == before
    again = await take(wiki.admin, other)
    assert again == out
    third = await make_space("team", "Dritter Bereich")
    await bring(wiki.admin, third, dict(again))
    assert await take(wiki.admin, third) == again


async def test_an_exported_vault_keeps_files_of_a_locked_page_locked(
    wiki: Wiki, session: AsyncSession, other: Space
) -> None:
    page = await publish(
        wiki.moderator, await new_page(wiki.moderator, wiki.space.id, "Geheim", content_md="x")
    )
    file = await upload(wiki.moderator, page["id"])
    await lock(wiki.moderator, page["id"])
    assert not await may_ai(session, file)
    result = await bring(wiki.admin, other, dict(await take(wiki.admin, wiki.space)))
    assert result["skipped"] == []
    (copy,) = (await files_of(session, other)).values()
    assert (await pages(session, other))["Geheim"].no_ai
    assert not await may_ai(session, copy.id)


async def test_an_exported_vault_does_not_open_a_drafts_files(
    wiki: Wiki, session: AsyncSession, other: Space
) -> None:
    page = await new_page(wiki.moderator, wiki.space.id, "Entwurf", content_md="x")
    await upload(wiki.moderator, page["id"])
    await bring(wiki.admin, other, dict(await take(wiki.admin, wiki.space)))
    (copy,) = (await files_of(session, other)).values()
    holder = await session.get(Page, copy.page_id)
    assert holder is not None and holder.status == "draft"


async def test_a_file_the_note_does_not_show_keeps_its_page_and_only_its_lock(
    wiki: Wiki, session: AsyncSession, other: Space
) -> None:
    """Page and lock are said per file: an open file beside a locked one stays open."""
    for title in ("Offen", "Zu"):
        page = await new_page(wiki.moderator, wiki.space.id, title, content_md="x")
        page = await publish(wiki.moderator, page)
        await upload(wiki.moderator, page["id"], f"{title}.png")
        if title == "Zu":
            await lock(wiki.moderator, page["id"])
    await bring(wiki.admin, other, dict(await take(wiki.admin, wiki.space)))
    made = await pages(session, other)
    files = {file.filename: file for file in (await files_of(session, other)).values()}
    for title, open_ in (("Offen", True), ("Zu", False)):
        assert files[f"{title}.png"].page_id == made[title].id
        assert await may_ai(session, files[f"{title}.png"].id) is open_


async def test_a_draft_left_out_does_not_show_its_files_to_readers(
    wiki: Wiki, session: AsyncSession, other: Space
) -> None:
    page = await new_page(wiki.moderator, wiki.space.id, "Entwurf", content_md="x")
    await upload(wiki.moderator, page["id"])
    out: dict[str, bytes | str] = dict(await take(wiki.admin, wiki.space))
    [note] = [name for name in out if name.endswith(".md")]
    out[note] = out[note] + b"\xff"  # type: ignore[operator]
    result = await bring(wiki.admin, other, out)
    assert {skipped["reason"] for skipped in result["skipped"]} == {"invalid_text"}
    assert len(result["skipped"]) == 2 and not await files_of(session, other)


async def test_an_archive_of_an_earlier_release_still_arrives(
    wiki: Wiki, session: AsyncSession
) -> None:
    """Its marker says the locks alone; a file it does not name is locked in doubt."""
    await bring(
        wiki.admin,
        wiki.space,
        {
            marker.PATH: '{"files": {"a.png": true, "b.png": false}, "order": ["B", "A"]}',
            "A.md": "![[a.png]] ![[b.png]]",
            "B.md": "x",
            "a.png": PNG,
            "b.png": PNG,
            "c.png": PNG,
        },
    )
    files = await files_of(session, wiki.space)
    assert {path: file.no_ai for path, file in files.items()} == {
        "a.png": True,
        "b.png": False,
        "c.png": True,
    }
    made = await pages(session, wiki.space)
    assert files["b.png"].page_id == made["A"].id
    assert made["B"].sort_order < made["A"].sort_order


@pytest.mark.parametrize("title", ["A\x00B", "A\ud800B", "A\rB", "A\nB"])
async def test_a_title_no_page_can_have_does_not_break_the_import(
    wiki: Wiki, session: AsyncSession, other: Space, title: str
) -> None:
    """Only a damaged marker says one: the link stays as written."""
    about = json.dumps({"files": {}, "order": [], "titles": {"ziel": title, "gut": "Gut?"}})
    notes = {"Ziel.md": "x", "Gut.md": "y", "N.md": "[[Ziel]] [[Gut]]"}
    await bring(wiki.admin, other, {marker.PATH: about, **notes})
    assert (await pages(session, other))["N"].content_md == "[[Ziel]] [[Gut?]]"
