"""Who reaches a converted file (plan M5 rest, decision 8, U2, review focus 1, task 4):
the preview, "Neu umwandeln" and "Als Seite anlegen" answer for a file whose page she
cannot read exactly as for an id nobody has: a draft without `page.edit`, a page in
the trash, a space she is no member of, an agent without membership. An admin outside
the space reaches it as the download does (by its id, the look into the space
audited); no new way."""

import uuid
from typing import Any

import pytest
from httpx import AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.errors import NotFound
from app.core.principal import Principal, SystemRole
from app.modules.audit.models import AuditLog
from app.modules.wiki.conversion_pages import AsPage
from app.modules.wiki.conversions import ConversionService
from tests.factories_conversion import converted, failed, uploaded
from tests.factories_wiki import Wiki, new_page, publish

TEXT = "# Bericht\n\nInhalt der Datei\n"


async def _ask(client: AsyncClient, route: str, attachment_id: str, space_id: str) -> Response:
    base = f"/api/attachments/{attachment_id}"
    if route == "markdown":
        return await client.get(f"{base}/markdown")
    if route == "conversion":
        return await client.post(f"{base}/conversion", json={"version": 1})
    return await client.post(f"{base}/page", json={"space_id": space_id})


ROUTES = ("markdown", "conversion", "page")


def _unknown(r: Response) -> tuple[int, str]:
    return r.status_code, r.json()["error"]["code"]


async def _file(wiki: Wiki, session: AsyncSession, page: dict[str, Any]) -> dict[str, Any]:
    body = await uploaded(wiki.editor, page, "bericht.md", TEXT.encode())
    await converted(session, body["id"], TEXT)
    return body


async def _same_as_unknown(client: AsyncClient, attachment_id: str, space_id: str) -> None:
    for route in ROUTES:
        seen = await _ask(client, route, attachment_id, space_id)
        unknown = await _ask(client, route, str(uuid.uuid4()), space_id)
        assert _unknown(seen) == _unknown(unknown) == (404, "attachment.not_found"), route
        assert seen.json()["error"].keys() == unknown.json()["error"].keys()


async def test_a_draft_is_unknown_to_who_may_not_edit(wiki: Wiki, session: AsyncSession) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Entwurf")
    body = await _file(wiki, session, page)
    await _same_as_unknown(wiki.viewer, body["id"], wiki.space_id)
    assert (await wiki.editor.get(f"/api/attachments/{body['id']}/markdown")).status_code == 200


async def test_a_page_in_the_trash_hides_its_files(wiki: Wiki, session: AsyncSession) -> None:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Alt"))
    body = await _file(wiki, session, page)
    r = await wiki.moderator.post(
        f"/api/pages/{page['id']}/trash", json={"version": page["version"]}
    )
    assert r.status_code == 204, r.text
    await _same_as_unknown(wiki.editor, body["id"], wiki.space_id)


async def test_another_space_is_unknown_to_its_outsider(wiki: Wiki, session: AsyncSession) -> None:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Team"))
    body = await _file(wiki, session, page)
    await _same_as_unknown(wiki.outsider, body["id"], wiki.space_id)


async def test_an_admin_outside_reaches_it_as_the_download_does(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Team"))
    body = await _file(wiki, session, page)
    download = await wiki.admin.get(f"/api/attachments/{body['id']}")
    preview = await wiki.admin.get(f"/api/attachments/{body['id']}/markdown")
    assert download.status_code == preview.status_code == 200
    looks = await session.scalars(
        select(AuditLog).where(
            AuditLog.action == "space.admin_access", AuditLog.actor_id == wiki.users["admin"].id
        )
    )
    assert [a.target_id for a in looks] == [wiki.space.id]


@pytest.mark.parametrize("route", ROUTES)
async def test_an_agent_without_membership_finds_nothing(
    wiki: Wiki, session: AsyncSession, route: str
) -> None:
    page = await publish(wiki.editor, await new_page(wiki.editor, wiki.space_id, "Team"))
    body = await _file(wiki, session, page)
    agent = Actor(wiki.space.org_id, Principal.agent(uuid.uuid4()), SystemRole.MEMBER, frozenset())
    attachment_id = uuid.UUID(body["id"])
    with pytest.raises(NotFound) as unseen:
        if route == "markdown":
            await ConversionService(session).markdown(agent, attachment_id)
        elif route == "conversion":
            await ConversionService(session).retry(agent, attachment_id, 1)
        else:
            await AsPage(session).create(
                agent, attachment_id, space_id=wiki.space.id, parent_id=None, title=None
            )
    assert unseen.value.code == "attachment.not_found"


async def test_a_failed_files_retry_is_unknown_where_its_page_is(
    wiki: Wiki, session: AsyncSession
) -> None:
    page = await new_page(wiki.editor, wiki.space_id, "Entwurf")
    body = await uploaded(wiki.editor, page, "a.txt", b"eins\n")
    row = await failed(session, body["id"])
    for client in (wiki.viewer, wiki.outsider):
        r = await client.post(
            f"/api/attachments/{body['id']}/conversion", json={"version": row.version}
        )
        assert _unknown(r) == (404, "attachment.not_found")
