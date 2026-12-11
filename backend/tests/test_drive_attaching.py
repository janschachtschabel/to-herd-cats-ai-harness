"""Attaching through a space's connection (plan M11 decision 7, task 4): only who holds
`drive.moderate` there, or a file below a folder already linked there through it, and
only to targets of that space; never through another person's connection. A new space
connection adopts the space's orphaned links (decision 3); attaching over an orphaned
link binds it anew. `below` walks up at most five parents, before the write."""

import uuid

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFound
from app.modules.drive import below, links
from app.modules.drive.client import DriveClient
from app.modules.drive.link_models import DriveLink, Target, TargetKind
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.links import LinkService
from app.modules.drive.remote import FOLDER_MIME, RemoteFile
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_calendar import actor_of
from tests.factories_dms import People
from tests.factories_drive import LINKS, REPORT, LinkedFile, fixed_access, linked_file, target_links
from tests.factories_drive_accounts import (
    ACCOUNTS,
    _drive_stub,
    _oauth_stub,
    connect,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
    space_account,
)
from tests.factories_spaces import MakeSpace
from tests.factories_tickets import new_ticket
from tests.support.google_drive_stub import DriveStub
from tests.support.oauth_stub import OAuthStub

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


def _space_file(stub: DriveStub, files: LinkedFile, file_id: str, **kwargs: object) -> None:
    stub.state.add(file_id, f"{file_id}.txt", **kwargs)  # type: ignore[arg-type]
    stub.state.only[file_id] = {files.space_token}


async def _attach(client: object, files: LinkedFile, account: str, file_id: str) -> object:
    return await client.post(  # type: ignore[attr-defined]
        target_links("ticket", files.ticket["number"]),
        json={"account_id": account, "file_id": file_id},
    )


async def test_an_editor_cannot_attach_an_unlinked_file_through_the_space_account(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    _space_file(drive_google, linked_file, "f-plan")
    r = await _attach(people.alice, linked_file, linked_file.space_account, "f-plan")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")  # type: ignore[attr-defined]


async def test_a_moderator_attaches_any_file_of_the_space_account(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    _space_file(drive_google, linked_file, "f-plan")
    r = await _attach(people.bob, linked_file, linked_file.space_account, "f-plan")
    assert r.status_code == 201, r.text  # type: ignore[attr-defined]
    assert r.json()["via_space"] is True  # type: ignore[attr-defined]


async def test_an_editor_attaches_a_file_below_a_linked_folder(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    _space_file(drive_google, linked_file, "d-team", mime=FOLDER_MIME)
    _space_file(drive_google, linked_file, "d-sub", mime=FOLDER_MIME, parents=["d-team"])
    _space_file(drive_google, linked_file, "f-deep", parents=["d-sub"])
    _space_file(drive_google, linked_file, "f-beside")
    folder = await people.bob.post(
        target_links("space", linked_file.space.id),
        json={"account_id": linked_file.space_account, "file_id": "d-team"},
    )
    assert folder.status_code == 201, folder.text
    assert folder.json()["target"] == "space"
    r = await _attach(people.alice, linked_file, linked_file.space_account, "f-deep")
    assert r.status_code == 201, r.text  # type: ignore[attr-defined]
    r = await _attach(people.alice, linked_file, linked_file.space_account, "f-beside")
    assert r.status_code == 404  # type: ignore[attr-defined]


async def test_a_space_accounts_file_attaches_only_within_its_space(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, make_space: MakeSpace
) -> None:
    _space_file(drive_google, linked_file, "f-plan")
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["bob"], SpaceRole.MODERATOR)]
    )
    ticket = await new_ticket(people.bob, south.id, "Anderswo")
    r = await people.bob.post(
        target_links("ticket", ticket["number"]),
        json={"account_id": linked_file.space_account, "file_id": "f-plan"},
    )
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")


async def test_nobody_attaches_through_another_persons_account(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    before = len(drive_google.state.requests())
    r = await _attach(people.bob, linked_file, linked_file.alice_account, REPORT)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")  # type: ignore[attr-defined]
    r = await _attach(people.bob, linked_file, str(uuid.uuid4()), REPORT)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")  # type: ignore[attr-defined]
    assert len(drive_google.state.requests()) == before  # Google never asked


async def test_attaching_needs_the_targets_edit_right(
    people: People, linked_file: LinkedFile
) -> None:
    r = await _attach(people.carol, linked_file, linked_file.alice_account, REPORT)
    assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")  # type: ignore[attr-defined]
    r = await people.alice.post(  # the space itself: `drive.moderate`
        target_links("space", linked_file.space.id),
        json={"account_id": linked_file.alice_account, "file_id": REPORT},
    )
    assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")


async def test_a_new_space_connection_adopts_the_spaces_orphaned_links_and_no_personal_ones(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    drive_app: object,
    oauth_stub: OAuthStub,
    session: AsyncSession,
) -> None:
    _space_file(drive_google, linked_file, "f-plan")
    made = await _attach(people.bob, linked_file, linked_file.space_account, "f-plan")
    space_link = made.json()["id"]  # type: ignore[attr-defined]
    mine = linked_file.link["id"]
    for client, url in (
        (people.bob, f"{space_account(linked_file.space.id)}"),
        (people.alice, f"{ACCOUNTS}/{linked_file.alice_account}"),
    ):
        found = (await client.get(url)).json() if client is people.bob else None
        version = found["version"] if found else 2
        account = found["id"] if found else linked_file.alice_account
        r = await client.delete(f"{ACCOUNTS}/{account}", params={"version": version})
        assert r.status_code == 204, r.text
    rows = {
        str(row.id): row
        for row in await session.scalars(
            select(DriveLink).execution_options(populate_existing=True)
        )
    }
    assert rows[space_link].account_id is None and rows[mine].account_id is None
    again = await connect(people.bob, oauth_stub, drive_app, space_id=linked_file.space.id)  # type: ignore[arg-type]
    rows = {
        str(row.id): row
        for row in await session.scalars(
            select(DriveLink).execution_options(populate_existing=True)
        )
    }
    assert str(rows[space_link].account_id) == again.account["id"]
    assert rows[mine].account_id is None  # a personal connection's link stays orphaned


async def test_attaching_over_an_orphaned_link_rebinds_it(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    drive_app: object,
    oauth_stub: OAuthStub,
) -> None:
    r = await people.alice.delete(f"{ACCOUNTS}/{linked_file.alice_account}", params={"version": 2})
    assert r.status_code == 204, r.text
    again = await connect(people.alice, oauth_stub, drive_app)  # type: ignore[arg-type]
    drive_google.state.only[REPORT].add(oauth_stub.state.issued[-1])
    r = await _attach(people.alice, linked_file, again.account["id"], REPORT)
    assert r.status_code == 201, r.text  # type: ignore[attr-defined]
    rebound = r.json()  # type: ignore[attr-defined]
    assert rebound["id"] == linked_file.link["id"]
    assert rebound["version"] == linked_file.link["version"] + 1
    found = (await people.alice.get(f"{LINKS}/{rebound['id']}")).json()
    assert found["access"] is True


async def test_below_asks_at_most_five_times_and_before_the_write(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chain = [f"d-{n}" for n in range(8)]  # d-0 the top, d-7 holds the file
    for n, folder in enumerate(chain):
        drive_google.state.add(folder, folder, mime=FOLDER_MIME, parents=chain[n - 1 : n])
    client = DriveClient(fixed_access(drive_google)[0], base=drive_google.base)
    file = RemoteFile("f-x", "x", "text/plain", False, 1, None, ("d-7",))
    before = len(drive_google.state.requests())
    assert await below.below(client, {"d-2"}, file) is True  # d-7 … d-3: five asked
    assert len(drive_google.state.requests()) - before == 5
    before = len(drive_google.state.requests())
    assert await below.below(client, {"d-1"}, file) is False  # one more would be needed
    assert len(drive_google.state.requests()) - before == 5
    assert await below.below(client, {"d-7"}, file) is True  # a direct parent: no call
    # Through the API: the walk is done before anything is written.
    order: list[str] = []
    walked = below.below

    async def noting(*args: object, **kwargs: object) -> bool:
        order.append("below")
        return await walked(*args, **kwargs)  # type: ignore[arg-type]

    adding = LinkRepository.add

    async def noted_add(self: LinkRepository, link: DriveLink) -> DriveLink:
        order.append("write")
        return await adding(self, link)

    monkeypatch.setattr(links, "below", noting)
    monkeypatch.setattr(LinkRepository, "add", noted_add)
    _space_file(drive_google, linked_file, "d-team", mime=FOLDER_MIME)
    _space_file(drive_google, linked_file, "f-deep", parents=["d-team"])
    folder = await people.bob.post(
        target_links("space", linked_file.space.id),
        json={"account_id": linked_file.space_account, "file_id": "d-team"},
    )
    assert folder.status_code == 201
    order.clear()
    r = await _attach(people.alice, linked_file, linked_file.space_account, "f-deep")
    assert r.status_code == 201  # type: ignore[attr-defined]
    assert order == ["below", "write"]


@pytest.mark.parametrize("change", ["paused", "needs_reconnect", "gone"])
async def test_a_connection_that_stops_while_google_answers_attaches_nothing(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    change: str,
) -> None:
    """Review M11 R4-2: the write judges the connection as the database holds it then,
    not as the session read it before Google was asked."""
    _space_file(drive_google, linked_file, "f-late")
    account = uuid.UUID(linked_file.space_account)
    statements = {
        "paused": "UPDATE drive_account SET state = 'paused', pause_code = 'switch_off'"
        " WHERE id = :id",
        "needs_reconnect": "UPDATE drive_account SET state = 'needs_reconnect' WHERE id = :id",
        "gone": "DELETE FROM drive_account WHERE id = :id",
    }

    async def stop_it() -> None:  # beside the service, as another session would
        await session.execute(text(statements[change]), {"id": account})

    actor = await actor_of(session, people.users["bob"])  # moderates the space
    target = Target(TargetKind.TICKET, linked_file.ticket["number"])
    with pytest.raises(NotFound) as refused:
        await LinkService(session, stop_it).attach(actor, target, account, "f-late")
    assert refused.value.code == "drive.file_not_found"
    assert (
        await LinkRepository(session, actor.org_id).count(
            TargetKind.TICKET, uuid.UUID(linked_file.ticket["id"])
        )
        == 1
    )  # the report alone
