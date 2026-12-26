"""The files of pages that go into the trash and come back: whoever read a picture before
reads it after, as long as a published page shows it, and no lock for AI is lost."""

import random
import time
import uuid

from httpx import AsyncClient
from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.wiki.models import Attachment, Page
from tests.factories_vault import Vault, vault
from tests.factories_wiki import new_page, publish
from tests.test_vault_files import lock, may_ai, upload

__all__ = ["vault"]


def shows(file: uuid.UUID) -> str:
    return f"![Logo](/api/attachments/{file})"


async def make(client: AsyncClient, space: uuid.UUID, title: str, text: str = "x") -> str:
    page = await new_page(client, space, title, content_md=text)
    return str((await publish(client, page))["id"])


async def with_picture(client: AsyncClient, space: uuid.UUID, title: str) -> tuple[str, uuid.UUID]:
    """A published page that shows a picture of its own."""
    page = await make(client, space, title)
    file = await upload(client, page, "Logo.png")
    version = await version_of(client, page)
    r = await client.patch(
        f"/api/pages/{page}", json={"content_md": shows(file), "version": version}
    )
    assert r.status_code == 200, r.text
    return page, file


async def version_of(client: AsyncClient, page: str) -> int:
    return int((await client.get(f"/api/pages/{page}")).json()["version"])


async def trash(client: AsyncClient, page: str) -> None:
    r = await client.post(
        f"/api/pages/{page}/trash", json={"version": await version_of(client, page)}
    )
    assert r.status_code == 204, r.text


async def restore(client: AsyncClient, page: str) -> None:
    r = await client.post(f"/api/pages/{page}/restore")
    assert r.status_code == 200, r.text


async def reads(client: AsyncClient, file: uuid.UUID) -> bool:
    return (await client.get(f"/api/attachments/{file}")).status_code == 200


async def test_a_draft_takes_no_picture_from_the_readers_of_a_restored_page(vault: Vault) -> None:
    c, reader, space = vault.wiki.moderator, vault.wiki.viewer, vault.space_id
    page, file = await with_picture(c, space, "Offen")
    await new_page(c, space, "Entwurf", content_md=shows(file))
    assert await reads(reader, file)
    await trash(c, page)
    assert not await reads(reader, file)
    await restore(c, page)
    assert await reads(reader, file)


async def test_a_restored_page_shows_a_picture_that_went_on_into_the_trash(vault: Vault) -> None:
    c, reader, space = vault.wiki.moderator, vault.wiki.viewer, vault.space_id
    first, file = await with_picture(c, space, "Eins")
    second = await make(c, space, "Zwei", shows(file))
    await trash(c, first)
    assert await reads(reader, file)
    await trash(c, second)
    assert not await reads(reader, file)
    await restore(c, first)
    assert await reads(reader, file)
    await restore(c, second)
    assert await reads(reader, file)


async def test_a_page_restored_with_its_parent_shows_its_picture(vault: Vault) -> None:
    c, reader, space = vault.wiki.moderator, vault.wiki.viewer, vault.space_id
    other, file = await with_picture(c, space, "Andere")
    top = await make(c, space, "Oben")
    child = await new_page(c, space, "Unten", parent_id=top, content_md=shows(file))
    await publish(c, child)
    await trash(c, top)
    await trash(c, other)
    await restore(c, top)
    assert await reads(reader, file)


async def test_a_restored_page_takes_no_file_of_a_live_page(vault: Vault) -> None:
    c, space = vault.wiki.moderator, vault.space_id
    owner, file = await with_picture(c, space, "Besitzer")
    guest = await make(c, space, "Gast", shows(file))
    await trash(c, guest)
    await restore(c, guest)
    row = await vault.session.get_one(Attachment, file, populate_existing=True)
    assert str(row.page_id) == owner


async def test_a_picture_open_to_ai_goes_to_a_page_open_to_ai(vault: Vault) -> None:
    c, space = vault.wiki.moderator, vault.space_id
    page, file = await with_picture(c, space, "Offen")
    await lock(c, await make(c, space, "Zu", shows(file)))
    await make(c, space, "Auch offen", shows(file))
    await trash(c, page)
    assert await may_ai(vault.session, file)
    await restore(c, page)
    assert await may_ai(vault.session, file)


async def test_a_picture_only_a_locked_page_shows_is_locked_for_good(vault: Vault) -> None:
    """In doubt locked: whether it was the locked page's own, nobody knows any more."""
    c, space = vault.wiki.moderator, vault.space_id
    page, file = await with_picture(c, space, "Offen")
    await lock(c, await make(c, space, "Zu", shows(file)))
    await trash(c, page)
    await restore(c, page)
    assert await reads(vault.wiki.viewer, file)
    assert not await may_ai(vault.session, file)


async def test_a_picture_taken_back_from_a_locked_page_stays_locked(vault: Vault) -> None:
    c, space = vault.wiki.moderator, vault.space_id
    closed, file = await with_picture(c, space, "Zu")
    await lock(c, closed)
    page = await make(c, space, "Offen", shows(file))
    await trash(c, page)
    await trash(c, closed)
    await restore(c, page)
    assert await reads(vault.wiki.viewer, file)
    assert not await may_ai(vault.session, file)


async def test_many_files_in_a_large_space_go_quickly(vault: Vault) -> None:
    """300 files, 2,000 pages: the space's tree is locked meanwhile."""
    c, s, space = vault.wiki.moderator, vault.session, vault.space_id
    page = await make(c, space, "Viele")
    file = await upload(c, page, "Logo.png")
    ids = [uuid.uuid4() for _ in range(299)]
    await copy(s, Attachment, file, [{"id": i, "storage_key": i.hex} for i in ids])
    model = await make(c, space, "Gross")
    words = random.Random(1).choices([f"wort{n}" for n in range(3000)], k=400)
    rows = [
        {"id": uuid.uuid4(), "slug": f"s{n}", "path": f"s{n}", "content_md": " ".join(words)}
        for n in range(2000)
    ]
    for row, shown in zip(rows, ids, strict=False):
        row["content_md"] = f"{row['content_md']} {shows(shown)}"
    await copy(s, Page, uuid.UUID(model), rows)
    version = await version_of(c, page)
    began = time.perf_counter()
    r = await c.post(f"/api/pages/{page}/trash", json={"version": version})
    assert r.status_code == 204, r.text
    assert time.perf_counter() - began < 4  # 6.6 s with a look at every page per file
    left = await s.scalars(select(Attachment.id).where(Attachment.page_id == uuid.UUID(page)))
    assert list(left) == [file]


async def copy(
    session: AsyncSession,
    model: type[Attachment] | type[Page],
    of: uuid.UUID,
    rows: list[dict[str, object]],
) -> None:
    """Rows like the one with the id `of`."""
    table = model.__table__
    one = (await session.execute(select(table).where(table.c.id == of))).mappings().one()
    computed = {c.name for c in table.c if c.computed is not None} | {"search_tsv"}
    base = {name: value for name, value in one.items() if name not in computed}
    for at in range(0, len(rows), 200):
        await session.execute(insert(model), [base | row for row in rows[at : at + 200]])
