"""The walk of a linked folder (plan M11 decision 9, task 5): attaching a folder walks
it, level by level, within its budget (20 requests, 20 s, 200 folders, 5 levels); what
it found stands on the link (`folder_ids`, `walked_at`, `walk_truncated`); "Ordner neu
einlesen" walks again at the link's version. A walk never raises for Google's sake."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive import walk
from app.modules.drive.client import DriveClient
from app.modules.drive.link_models import DriveLink
from tests.factories_dms import People
from tests.factories_drive import LINKS, LinkedFile, fixed_access, linked_file, target_links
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
from tests.support.google_drive_stub import FOLDER, DriveStub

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


def tree(stub: DriveStub, root: str, *, depth: int, width: int) -> list[str]:
    """`root` and `width` folders below each folder, `depth` levels down; their ids,
    level by level, `root` first."""
    stub.state.add(root, f"{root} name", mime=FOLDER)
    made, level = [root], [root]
    for d in range(depth):
        below = []
        for parent in level:
            for w in range(width):
                folder = f"{parent}-{d}{w}"
                stub.state.add(folder, f"{folder} name", mime=FOLDER, parents=[parent])
                below.append(folder)
        made += below
        level = below
    return made


def walk_requests(stub: DriveStub) -> int:
    return sum(1 for r in stub.state.requests() if FOLDER in r.query.get("q", ""))


async def _link_row(session: AsyncSession, link_id: str) -> DriveLink:
    found = await session.scalar(
        select(DriveLink)
        .where(DriveLink.id == uuid.UUID(link_id))
        .execution_options(populate_existing=True)
    )
    assert found is not None
    return found


async def test_attaching_a_folder_walks_it_within_its_budget(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    folders = tree(drive_google, "d-top", depth=2, width=3)
    drive_google.state.add("f-in", "in.txt", parents=["d-top"])
    r = await people.alice.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.alice_account, "file_id": "d-top"},
    )
    assert r.status_code == 201, r.text
    shown = r.json()
    assert shown["kind"] == "folder" and shown["walked_at"] is not None
    assert shown["walk_truncated"] is False
    row = await _link_row(session, shown["id"])
    assert sorted(row.folder_ids or []) == sorted(folders)
    assert row.folder_ids is not None and row.folder_ids[0] == "d-top"
    assert 0 < walk_requests(drive_google) <= walk.CALLS
    # A file's link holds no walk.
    assert linked_file.link["walked_at"] is None
    assert (await _link_row(session, linked_file.link["id"])).folder_ids is None


async def test_a_folder_tree_over_the_walks_cap_is_marked_truncated(
    drive_egress: DriveStub,
) -> None:
    client = DriveClient(fixed_access(drive_egress)[0], base=drive_egress.base)
    tree(drive_egress, "d-wide", depth=2, width=15)  # 1 + 15 + 225 folders
    wide = await walk.folders_under(client, "d-wide")
    assert wide.truncated and len(wide.ids) == walk.MAX_FOLDERS
    assert len(set(wide.ids)) == len(wide.ids) and wide.ids[0] == "d-wide"

    chain = tree(drive_egress, "d-deep", depth=walk.MAX_DEPTH + 1, width=1)
    deep = await walk.folders_under(client, "d-deep")
    assert deep.truncated and deep.ids == tuple(chain[: walk.MAX_DEPTH + 1])

    whole = await walk.folders_under(client, chain[1])  # five levels below it, no more
    assert not whole.truncated and whole.ids == tuple(chain[1:])


async def test_a_walk_stops_at_its_requests_and_its_time(drive_egress: DriveStub) -> None:
    client = DriveClient(fixed_access(drive_egress)[0], base=drive_egress.base)
    chain = tree(drive_egress, "d-chain", depth=4, width=1)
    short = await walk.folders_under(client, "d-chain", calls=2)
    assert short.truncated and short.ids == tuple(chain[:3])
    assert walk_requests(drive_egress) == 2

    drive_egress.state.log.clear()
    none = await walk.folders_under(client, "d-chain", seconds=0)
    assert none.truncated and none.ids == ("d-chain",) and walk_requests(drive_egress) == 0


async def test_a_walk_keeps_what_it_found_when_google_fails(drive_egress: DriveStub) -> None:
    client = DriveClient(fixed_access(drive_egress)[0], base=drive_egress.base)
    chain = tree(drive_egress, "d-fail", depth=3, width=1)
    drive_egress.state.add("d-fail-x", "x", mime=FOLDER, parents=["d-fail"])
    drive_egress.state.fail(500)
    failed = await walk.folders_under(client, "d-fail")
    assert failed.truncated and failed.ids == ("d-fail",)

    drive_egress.state.unreadable.add(chain[1])  # gone meanwhile: Google answers 404
    gone = await walk.folders_under(client, "d-fail")
    assert gone.truncated and set(gone.ids) == {"d-fail", chain[1], "d-fail-x"}


async def test_rewalking_a_folder_takes_its_tree_anew_at_its_version(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    tree(drive_google, "d-re", depth=1, width=2)
    r = await people.alice.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.alice_account, "file_id": "d-re"},
    )
    assert r.status_code == 201, r.text
    link = r.json()
    drive_google.state.add("d-re-new", "new", mime=FOLDER, parents=["d-re"])

    stale = await people.alice.post(f"{LINKS}/{link['id']}/walk", json={"version": 99})
    assert (stale.status_code, stale.json()["error"]["code"]) == (
        409,
        "drive.link_version_conflict",
    )
    carol = await people.carol.post(f"{LINKS}/{link['id']}/walk", json={"version": 1})
    assert carol.status_code == 403  # a viewer cannot edit the ticket
    again = await people.alice.post(f"{LINKS}/{link['id']}/walk", json={"version": link["version"]})
    assert again.status_code == 200, again.text
    assert again.json()["version"] == link["version"] + 1
    row = await _link_row(session, link["id"])
    assert "d-re-new" in (row.folder_ids or [])

    file_link = linked_file.link
    r = await people.alice.post(f"{LINKS}/{file_link['id']}/walk", json={"version": 1})
    assert (r.status_code, r.json()["error"]["code"]) == (422, "drive.not_a_folder")
