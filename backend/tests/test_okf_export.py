"""A space as a bundle in the Open Knowledge Format (`wiki/okf/exporting.py`)."""

from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.spaces.models import Space
from app.modules.wiki.okf import index
from tests.factories_wiki import Wiki, new_page, publish
from tests.support.okf_check import front, problems
from tests.test_vault_zip import PNG, unpack


async def export(client: AsyncClient, space: Space) -> dict[str, bytes]:
    r = await client.get(f"/api/spaces/{space.id}/export", params={"format": "okf"})
    assert r.status_code == 200, r.text
    return unpack(r.content)


async def upload(client: AsyncClient, page: dict[str, Any], name: str, data: bytes) -> str:
    r = await client.post(
        f"/api/pages/{page['id']}/attachments",
        params={"filename": name},
        content=data,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


async def test_a_space_becomes_a_bundle(wiki: Wiki) -> None:
    editor, space = wiki.editor, wiki.space
    top = await publish(editor, await new_page(editor, space.id, "Bestellungen"))
    below = await new_page(
        editor,
        space.id,
        "Index",
        parent_id=top["id"],
        content_md=f"Siehe [[Bestellungen#Größe|dort]] und [so](/go/page/{top['id']}).",
    )
    picture = await upload(editor, top, "Bild 1.png", PNG)
    r = await editor.patch(
        f"/api/pages/{top['id']}",
        json={
            "content_md": f"# Größe\n\nEine Zeile je *Bestellung*.\n\n![B](/api/attachments/{picture})",
            "version": top["version"],
        },
    )
    assert r.status_code == 200, r.text

    bundle = await export(editor, space)
    assert problems(bundle) == []
    assert set(bundle) == {
        "index.md",
        "log.md",
        "bestellungen.md",
        "bestellungen/index.md",
        "bestellungen/index-page.md",
        "_attachments/bestellungen/Bild 1.png",
    }
    assert bundle["_attachments/bestellungen/Bild 1.png"] == PNG
    meta, body = front(bundle["bestellungen.md"].decode())
    assert meta is not None
    assert (meta["type"], meta["title"]) == ("Wiki Page", "Bestellungen")
    made = meta["generated"]
    assert isinstance(made, dict)
    assert made["by"] == f"human:{wiki.users['editor'].id}"
    assert "status" not in meta
    assert "![B](_attachments/bestellungen/Bild%201.png)" in body
    meta, body = front(bundle["bestellungen/index-page.md"].decode())
    assert meta is not None and meta["status"] == "draft"
    assert body == "Siehe [dort](../bestellungen.md#groesse) und [so](../bestellungen.md)."
    root = bundle["index.md"].decode()
    assert "* [Bestellungen](bestellungen.md) - Eine Zeile je Bestellung.\n" in root
    assert "* [Bestellungen](bestellungen/)\n" in root
    assert "* **Creation**: [Bestellungen](bestellungen.md)" in bundle["log.md"].decode()
    assert wiki.users["editor"].name.encode() not in b"".join(bundle.values())

    seen = await export(wiki.viewer, space)
    assert problems(seen) == []
    assert set(seen) == set(bundle) - {"bestellungen/index.md", "bestellungen/index-page.md"}
    assert below["id"].encode() not in b"".join(seen.values())
    assert b"index-page" not in b"".join(seen.values())


async def test_locks_are_named(wiki: Wiki, session: AsyncSession) -> None:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space.id, "Geheim"))
    await upload(wiki.editor, page, "a.png", PNG)
    wiki.space.ai_policy = "none"  # type: ignore[assignment]
    await session.flush()
    bundle = await export(wiki.viewer, wiki.space)
    assert problems(bundle) == []
    assert b"x-to-herd-cats-ai-locked: true" in bundle["geheim.md"]
    meta, _ = front(bundle["index.md"].decode())
    assert meta is not None
    assert meta["x-to-herd-cats-ai-locked-files"] == index.MANIFEST
    files = index.read_manifest(bundle[index.MANIFEST].decode())
    assert files == {"_attachments/geheim/a.png": True}


async def test_an_empty_space_is_a_bundle(wiki: Wiki) -> None:
    bundle = await export(wiki.viewer, wiki.space)
    assert set(bundle) == {"index.md", "log.md"}
    assert problems(bundle) == []


async def test_who_may_not_read_gets_nothing(wiki: Wiki) -> None:
    r = await wiki.outsider.get(f"/api/spaces/{wiki.space.id}/export", params={"format": "okf"})
    assert r.status_code == 404
