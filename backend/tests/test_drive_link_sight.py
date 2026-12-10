"""The one rule of who sees a Drive link as SQL (plan M11 task 4, `drive/sight.py`):
lists across targets read only targets in member spaces (never admin power; a draft only for who sees drafts), and
agents see no link in a `none` space or of a file locked for AI anywhere (I8)."""

import uuid

from sqlalchemy import ColumnElement, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai.models import AiPolicy, DataLocation
from app.modules.drive.link_models import DriveLink
from app.modules.drive.sight import for_agents_sql, readable_links_sql
from app.modules.spaces.models import Space
from app.modules.wiki.models import Page
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drive import LinkedFile, linked_file, target_links
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_wiki import new_page
from tests.support.google_drive_stub import DriveStub

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "oauth_stub",
    "public_url",
]


async def _ids(session: AsyncSession, rule: ColumnElement[bool]) -> set[str]:
    rows = await session.scalars(
        select(DriveLink.id).where(rule).execution_options(populate_existing=True)
    )
    return {str(i) for i in rows}


async def _attach(people: People, linked: LinkedFile, kind: str, ref: object, file_id: str) -> str:
    r = await people.alice.post(
        target_links(kind, ref), json={"account_id": linked.alice_account, "file_id": file_id}
    )
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


async def test_lists_read_links_of_member_spaces_only_and_never_a_trashed_page(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    drive_google.state.add("f-page", "Seite.txt")
    page = await new_page(people.alice, linked_file.space.id, "Notizen")
    on_page = await _attach(people, linked_file, "page", page["id"], "f-page")
    both = {linked_file.link["id"], on_page}
    alice = await actor_of(session, people.users["alice"])
    assert await _ids(session, readable_links_sql(alice)) == both
    carol = await actor_of(session, people.users["carol"])  # a viewer sees no draft
    assert await _ids(session, readable_links_sql(carol)) == {linked_file.link["id"]}
    for outside in ("admin", "gast"):  # an admin's power lists nothing
        actor = await actor_of(session, people.users[outside])
        assert await _ids(session, readable_links_sql(actor)) == set()
    trashed = await people.bob.post(
        f"/api/pages/{page['id']}/trash", json={"version": page["version"]}
    )
    assert trashed.status_code == 204, trashed.text
    assert await _ids(session, readable_links_sql(alice)) == {linked_file.link["id"]}


async def test_agents_see_no_link_in_a_none_space_or_of_a_file_locked_anywhere(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    org_id = people.users["alice"].org_id
    drive_google.state.add("f-page", "Seite.txt")
    page = await new_page(people.alice, linked_file.space.id, "Notizen")
    on_page = await _attach(people, linked_file, "page", page["id"], "f-page")
    report = linked_file.link["id"]
    assert await _ids(session, for_agents_sql(org_id)) == {report, on_page}
    # The page's own lock hides its links, and the same file anywhere else.
    await session.execute(update(Page).where(Page.id == uuid.UUID(page["id"])).values(no_ai=True))
    again = await _attach(people, linked_file, "ticket", linked_file.ticket["number"], "f-page")
    assert await _ids(session, for_agents_sql(org_id)) == {report}
    await session.execute(update(Page).where(Page.id == uuid.UUID(page["id"])).values(no_ai=False))
    assert await _ids(session, for_agents_sql(org_id)) == {report, on_page, again}
    # A link's own lock likewise.
    r = await people.bob.patch(f"/api/drive/links/{on_page}", json={"no_ai": True, "version": 1})
    assert r.status_code == 200, r.text
    assert await _ids(session, for_agents_sql(org_id)) == {report}
    # A space whose policy admits no AI, or not the run's data location.
    space = Space.id == linked_file.space.id
    await session.execute(update(Space).where(space).values(ai_policy=AiPolicy.NONE))
    assert await _ids(session, for_agents_sql(org_id)) == set()
    restricted = {"ai_policy": AiPolicy.RESTRICTED, "allowed_locations": ["eu"]}
    await session.execute(update(Space).where(space).values(**restricted))
    assert await _ids(session, for_agents_sql(org_id, DataLocation.EU)) == {report}
    assert await _ids(session, for_agents_sql(org_id, DataLocation.EXTERNAL)) == set()
