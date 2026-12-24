"""The Drive search (plan M11 decision 9, task 5): live at Google, below the folder links
the person reads, each through the connection its details would use; never a walk, at
most eight requests of at most forty folders, a cursor bound to the person and the
text, counted with the details."""

import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive import limit, search
from app.modules.spaces.models import SpaceKind, SpaceRole
from tests.factories_dms import People
from tests.factories_drive import LINK_KEYS, LinkedFile, linked_file, target_links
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
from tests.factories_spaces import MakeSpace
from tests.factories_tickets import new_ticket
from tests.support.google_drive_stub import FOLDER, DriveStub
from tests.test_drive_browse import team_folder
from tests.test_drive_walk import walk_requests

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

SEARCH = "/api/drive/search"
ITEM_KEYS = {
    "id",
    "name",
    "mime",
    "kind",
    "size",
    "modified",
    "web_link",
    "convertible",
    "copyable",
}


def hits(answer: Any) -> list[tuple[str, str]]:
    """(file id, link id) of each hit."""
    assert answer.status_code == 200, answer.text
    return [(h["file"]["id"], h["link"]["id"]) for h in answer.json()["items"]]


async def every_hit(client: Any, q: str) -> list[tuple[str, str]]:
    """The hits of every page."""
    found: list[tuple[str, str]] = []
    cursor = None
    while True:
        answer = await client.get(SEARCH, params={"q": q, **({"cursor": cursor} if cursor else {})})
        found += hits(answer)
        cursor = answer.json()["next_cursor"]
        if cursor is None:
            return found


def searches(stub: DriveStub) -> list[Any]:
    return [r for r in stub.state.requests() if "fullText" in r.query.get("q", "")]


def quarterly(stub: DriveStub, *file_ids: str) -> None:
    for file_id in file_ids:
        stub.state.files[file_id].content = b"Quartalszahlen Nord"


async def alice_folder(
    people: People, files: LinkedFile, stub: DriveStub, number: int, folder: str = "d-alice"
) -> dict[str, Any]:
    """`folder` with `f-<folder>` in it, only alice's token opens them, attached to the
    ticket `number` through her own connection."""
    stub.state.add(folder, f"{folder} name", mime=FOLDER)
    stub.state.add(f"f-{folder}", f"f-{folder} name", parents=[folder], content=b"Quartal")
    for file_id in (folder, f"f-{folder}"):
        stub.state.only[file_id] = {files.alice_token}
    r = await people.alice.post(
        target_links("ticket", number), json={"account_id": files.alice_account, "file_id": folder}
    )
    assert r.status_code == 201, r.text
    link: dict[str, Any] = r.json()
    return link


async def test_search_finds_files_below_linked_folders_i_may_read_and_nothing_else(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, make_space: MakeSpace
) -> None:
    team = await team_folder(people, linked_file, drive_google)
    quarterly(drive_google, "f-deep", "f-in", "f-secret")
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["alice"], SpaceRole.EDITOR)]
    )
    ticket = await new_ticket(people.alice, south.id, "Anderswo")
    hers = await alice_folder(people, linked_file, drive_google, ticket["number"])
    found = await people.carol.get(SEARCH, params={"q": "Quartal"})
    assert sorted(hits(found)) == [("f-deep", team["id"]), ("f-in", team["id"])]
    item = found.json()["items"][0]
    assert set(item["link"]) == LINK_KEYS and set(item["file"]) == ITEM_KEYS
    assert found.json()["truncated"] is False
    # alice reads both spaces: her folder through her own connection as well.
    assert sorted(await every_hit(people.alice, "Quartal")) == [
        ("f-d-alice", hers["id"]),
        ("f-deep", team["id"]),
        ("f-in", team["id"]),
    ]
    # Who reads no linked folder asks Google nothing.
    before = len(drive_google.state.requests())
    assert hits(await people.gast.get(SEARCH, params={"q": "Quartal"})) == []
    assert len(drive_google.state.requests()) == before


async def test_a_search_never_walks(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    await team_folder(people, linked_file, drive_google)
    quarterly(drive_google, "f-deep")
    walked = walk_requests(drive_google)
    assert walked > 0  # attaching walked
    before = len(drive_google.state.requests())
    assert [f for f, _ in hits(await people.carol.get(SEARCH, params={"q": "Quartal"}))] == [
        "f-deep"
    ]
    asked = drive_google.state.requests()[before:]
    assert len(asked) == 2 and "fullText" in asked[0].query["q"]
    # The hit's folder is checked upward live (review M11 R5-4): one `files.get`.
    assert asked[1].path.endswith("/files/d-sub") and "q" not in asked[1].query
    assert walk_requests(drive_google) == walked


async def test_search_never_uses_another_persons_account(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    hers = await alice_folder(people, linked_file, drive_google, linked_file.ticket["number"])
    before = len(drive_google.state.requests())
    # bob reads the ticket; the folder came through alice's own connection: never his.
    assert hits(await people.bob.get(SEARCH, params={"q": "Quartal"})) == []
    assert len(drive_google.state.requests()) == before
    assert await every_hit(people.alice, "Quartal") == [("f-d-alice", hers["id"])]
    tokens = {r.headers.get("authorization") for r in searches(drive_google)}
    assert tokens == {f"Bearer {linked_file.alice_token}"}


async def test_more_folders_than_fit_eight_queries_of_forty_are_searched_in_part_and_say_so(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    team = await team_folder(people, linked_file, drive_google)
    drive_google.state.strict_parents = False
    many = [f"d-x{i:03}" for i in range(400)]  # ten requests of forty
    await session.execute(
        text("UPDATE drive_link SET folder_ids = CAST(:f AS jsonb) WHERE id = :i"),
        {"f": json.dumps(many[:200]), "i": team["id"]},
    )
    second = await people.bob.post(
        target_links("space", linked_file.space.id),
        json={"account_id": linked_file.space_account, "file_id": "d-other"},
    )
    assert second.status_code == 201, second.text
    await session.execute(
        text("UPDATE drive_link SET folder_ids = CAST(:f AS jsonb) WHERE id = :i"),
        {"f": json.dumps(many[200:]), "i": second.json()["id"]},
    )
    # The hits' folders must lie below the linked ones (checked upward live, R5-4).
    drive_google.state.add("d-x000", "x000", mime=FOLDER, parents=["d-team"])
    drive_google.state.add("d-x399", "x399", mime=FOLDER, parents=["d-other"])
    drive_google.state.add("f-first", "erste", parents=["d-x000"], content=b"Quartal")
    drive_google.state.add("f-last", "letzte", parents=["d-x399"], content=b"Quartal")
    for file_id in ("f-first", "f-last", "d-x000", "d-x399"):
        drive_google.state.only[file_id] = {linked_file.space_token}
    found: list[str] = []
    cursor = None
    pages = 0
    while True:
        params = {"q": "Quartal", **({"cursor": cursor} if cursor else {})}
        answer = await people.carol.get(SEARCH, params=params)
        found += [f for f, _ in hits(answer)]
        assert answer.json()["truncated"] is True
        cursor, pages = answer.json()["next_cursor"], pages + 1
        if cursor is None:
            break
    assert found == ["f-first"] and pages == 2
    asked = searches(drive_google)
    assert len(asked) == search.MAX_REQUESTS
    assert all(r.query["q"].count(" in parents") <= 40 for r in asked)


async def test_a_cursor_continues_across_queries_and_is_bound_to_its_text(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    team = await team_folder(people, linked_file, drive_google)
    quarterly(drive_google, "f-deep", "f-in")
    hers = await alice_folder(people, linked_file, drive_google, linked_file.ticket["number"])
    seen: list[tuple[str, str]] = []
    first = await people.alice.get(SEARCH, params={"q": "Quartal", "limit": 1})
    seen += hits(first)
    cursor = first.json()["next_cursor"]
    for _ in range(2):
        page = await people.alice.get(SEARCH, params={"q": "Quartal", "limit": 1, "cursor": cursor})
        seen += hits(page)
        cursor = page.json()["next_cursor"]
    assert cursor is None
    assert seen == [("f-deep", team["id"]), ("f-in", team["id"]), ("f-d-alice", hers["id"])]
    # Bound to the text and the person.
    again = await people.alice.get(SEARCH, params={"q": "Quartal", "limit": 1})
    kept = again.json()["next_cursor"]
    for client, q in ((people.alice, "Quartalszahlen"), (people.carol, "Quartal")):
        r = await client.get(SEARCH, params={"q": q, "limit": 1, "cursor": kept})
        assert (r.status_code, r.json()["error"]["code"]) == (422, "validation_failed")
    # The folders searched changed since: search again.
    assert (await people.alice.delete(f"/api/drive/links/{hers['id']}")).status_code == 204
    r = await people.alice.get(SEARCH, params={"q": "Quartal", "limit": 1, "cursor": kept})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "drive.search_changed")


async def test_search_and_details_share_one_rate_limit(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    await team_folder(people, linked_file, drive_google)
    monkeypatch.setattr(limit, "LIMIT", 2)
    assert (await people.carol.get(f"/api/drive/links/{linked_file.link['id']}")).status_code == 200
    assert (await people.carol.get(SEARCH, params={"q": "Quartal"})).status_code == 200
    before = len(drive_google.state.requests())
    r = await people.carol.get(SEARCH, params={"q": "Quartal"})
    assert (r.status_code, r.json()["error"]["code"]) == (429, "drive.limited")
    assert len(drive_google.state.requests()) == before


async def test_a_refused_connection_is_told_and_its_folders_left_out(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    await team_folder(people, linked_file, drive_google)
    quarterly(drive_google, "f-deep")
    drive_google.state.fail(403, "insufficientPermissions")
    found = await people.carol.get(SEARCH, params={"q": "Quartal"})
    assert hits(found) == [] and found.json()["truncated"] is True
    state = await session.scalar(
        text("SELECT state FROM drive_account WHERE id = :i"), {"i": linked_file.space_account}
    )
    assert state == "needs_reconnect"
