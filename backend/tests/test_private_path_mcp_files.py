"""Plan M5 rest, task 5 (decision 10, U2, U3): converted files over `/mcp`. A token
finds and reads a file only where it would read its page (the person's rights, the
token's spaces, the policy for the organisation's MCP data location); never on a draft,
never a file or page locked for AI. Whatever it may not read answers exactly like an
unknown id, and `search` names neither the file nor its page."""

import uuid
from typing import Any

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User
from tests.factories_conversion import converted, uploaded
from tests.factories_mcp_endpoint import Connect, text_of
from tests.factories_spaces import MakeSpace
from tests.factories_tokens import mcp_on, new_token
from tests.test_mcp_read_tools import NOT_FOUND, _world

WORD = "Fischgraete"


async def _file(
    session: AsyncSession, client: AsyncClient, page: dict[str, Any], name: str
) -> dict[str, Any]:
    body = await uploaded(client, page, f"datei-{name}.txt", b"x\n")
    await converted(session, body["id"], f"{WORD} geheimtext-{name}")
    return body


async def test_a_token_reads_a_file_only_where_it_reads_its_page(
    session: AsyncSession,
    owner: AsyncClient,
    member_client: AsyncClient,
    member: User,
    make_space: MakeSpace,
    connect: Connect,
) -> None:
    world = await _world(session, owner, member_client, member, make_space)
    files = {
        name: await _file(session, member_client, world.pages[name], name)
        for name in ("any", "none", "eu", "draft")
    }
    files["elsewhere"] = await _file(session, owner, world.pages["elsewhere"], "elsewhere")
    files["locked_page"] = await _file(session, owner, world.pages["locked"], "locked_page")
    locked = await _file(session, member_client, world.pages["any"], "locked")
    r = await owner.put(
        f"/api/attachments/{locked['id']}/ai-lock", json={"no_ai": True, "version": 1}
    )
    assert r.status_code == 200, r.text
    files["locked"] = locked
    await mcp_on(owner)  # external: `eu` is shut, `none` always
    everything = await new_token(member_client)
    scoped = await new_token(member_client, space_ids=[str(world.spaces["eu"].id)])
    async with connect(everything["secret"]) as client:
        found = text_of(await client.call_tool("search", {"query": WORD}))
        read = {
            name: text_of(await client.call_tool("read_attachment", {"attachment_id": f["id"]}))
            for name, f in files.items()
        }
        unknown = text_of(
            await client.call_tool("read_attachment", {"attachment_id": str(uuid.uuid4())})
        )
    async with connect(scoped["secret"]) as client:
        outside = text_of(
            await client.call_tool("read_attachment", {"attachment_id": files["any"]["id"]})
        )
        scoped_found = text_of(await client.call_tool("search", {"query": WORD}))

    assert f"file id={files['any']['id']}" in found and "datei-any.txt" in found
    assert "geheimtext-any" in read["any"]
    assert unknown == NOT_FOUND
    for name in ("none", "eu", "draft", "elsewhere", "locked_page", "locked"):
        assert read[name] == unknown, name  # exactly like an unknown id
        assert f"datei-{name}.txt" not in found and f"geheimtext-{name}" not in found, name
    for title in ("Zebra none", "Zebra eu", "Zebra fremd", "Entwurf", "gesperrt"):
        assert title not in found
    assert outside == NOT_FOUND  # outside the token's spaces
    assert scoped_found == NOT_FOUND  # its one space is shut for this location
