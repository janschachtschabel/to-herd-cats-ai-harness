"""Browsing Drive (plan M11 decision 7, task 5): a linked folder's content, each step of
a path checked downward at Google, through the connection the link's details would use
(the space's only for what was linked through it, I3); a whole account only for who
manages it. Both are counted and page by a sealed cursor."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive import limit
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


def children(link_id: str) -> str:
    return f"/api/drive/links/{link_id}/children"


def browse(account_id: str) -> str:
    return f"/api/drive/accounts/{account_id}/browse"


def names(answer: Any) -> list[str]:
    assert answer.status_code == 200, answer.text
    return [item["name"] for item in answer.json()["items"]]


def space_files(stub: DriveStub, files: LinkedFile, *added: tuple[str, str, list[str]]) -> None:
    """Files only the space's connection opens: (id, mime, parents)."""
    for file_id, mime, parents in added:
        stub.state.add(file_id, f"{file_id} name", mime=mime, parents=parents)
        stub.state.only[file_id] = {files.space_token}


async def team_folder(people: People, files: LinkedFile, stub: DriveStub) -> dict[str, Any]:
    """`d-team` (with `d-sub`/`f-deep` and `f-in`) linked to the ticket through the
    space's connection by bob; `d-other` (with `f-secret`) is in the same account,
    never linked."""
    space_files(
        stub,
        files,
        ("d-team", FOLDER, []),
        ("d-sub", FOLDER, ["d-team"]),
        ("f-deep", "text/plain", ["d-sub"]),
        ("f-in", "text/plain", ["d-team"]),
        ("d-other", FOLDER, []),
        ("f-secret", "text/plain", ["d-other"]),
    )
    r = await people.bob.post(
        target_links("ticket", files.ticket["number"]),
        json={"account_id": files.space_account, "file_id": "d-team"},
    )
    assert r.status_code == 201, r.text
    link: dict[str, Any] = r.json()
    return link


async def test_a_space_account_reaches_only_what_was_linked_through_it(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link = await team_folder(people, linked_file, drive_google)
    # carol (a viewer) reads the folder through the space's connection.
    assert names(await people.carol.get(children(link["id"]))) == ["d-sub name", "f-in name"]
    deep = await people.carol.get(children(link["id"]), params={"path": ["d-sub"]})
    assert names(deep) == ["f-deep name"]
    assert deep.json()["items"][0]["kind"] == "file"
    # An id outside the folder, also behind a forged path, and a file as a step: 404.
    for path in (["d-other"], ["d-sub", "d-other"], ["d-other", "d-sub"], ["f-in"]):
        r = await people.carol.get(children(link["id"]), params={"path": path})
        assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    r = await people.carol.get(children(link["id"]), params={"path": ["d"] * 6})
    assert r.status_code == 422  # at most five steps
    # Nobody outside the space learns of the link; a file's link is no folder.
    r = await people.gast.get(children(link["id"]))
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.link_not_found")
    r = await people.alice.get(children(linked_file.link["id"]))
    assert (r.status_code, r.json()["error"]["code"]) == (422, "drive.not_a_folder")


async def test_a_folder_link_made_through_her_own_account_is_browsed_through_hers(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    drive_google.state.add("d-mine", "Mein Ordner", mime=FOLDER)
    drive_google.state.add("f-mine", "Notiz", parents=["d-mine"])
    for file_id in ("d-mine", "f-mine"):
        drive_google.state.only[file_id] = {linked_file.alice_token}
    r = await people.alice.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.alice_account, "file_id": "d-mine"},
    )
    assert r.status_code == 201, r.text
    assert names(await people.alice.get(children(r.json()["id"]))) == ["Notiz"]
    # bob reads the ticket, but no connection of his opens the folder (the space's
    # serves only links made through it): the same 404 as for a folder that is gone.
    other = await people.bob.get(children(r.json()["id"]))
    assert (other.status_code, other.json()["error"]["code"]) == (404, "drive.file_not_found")


async def test_a_folders_cursor_is_bound_to_its_person_link_and_path(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link = await team_folder(people, linked_file, drive_google)
    first = await people.carol.get(children(link["id"]), params={"limit": 1})
    assert names(first) == ["d-sub name"]
    cursor = first.json()["next_cursor"]
    assert cursor
    second = await people.carol.get(children(link["id"]), params={"limit": 1, "cursor": cursor})
    assert names(second) == ["f-in name"] and second.json()["next_cursor"] is None
    for client, params in (
        (people.alice, {"cursor": cursor}),  # another person
        (people.carol, {"cursor": cursor, "path": ["d-sub"]}),  # another path
        (people.carol, {"cursor": cursor[:-2] + ("A" if cursor[-2] != "A" else "B") + cursor[-1]}),
    ):
        r = await client.get(children(link["id"]), params=params)
        assert (r.status_code, r.json()["error"]["code"]) == (422, "validation_failed")


async def test_only_who_manages_an_account_browses_all_of_it(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    state = drive_google.state
    state.add("root", "Meine Ablage", mime=FOLDER)
    state.add("f-loose", "Lose Notiz", parents=["root"])
    state.add("d-top", "Oben", mime=FOLDER, parents=["root"])
    state.add("f-plan", "Plan Nord", parents=["d-top"])
    mine = browse(linked_file.alice_account)
    assert names(await people.alice.get(mine)) == ["Oben", "Lose Notiz"]
    assert names(await people.alice.get(mine, params={"folder": "d-top"})) == ["Plan Nord"]
    assert names(await people.alice.get(mine, params={"q": "Plan"})) == ["Plan Nord"]
    # Another person's, an admin's view included: like an unknown id.
    for client in (people.bob, people.admin):
        r = await client.get(mine)
        assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.account_not_found")
    # The space's: who moderates the space; a reader 403, an outsider 404.
    theirs = browse(linked_file.space_account)
    assert (await people.bob.get(theirs)).status_code == 200
    for client in (people.alice, people.carol):
        assert (await client.get(theirs)).status_code == 403
    r = await people.gast.get(theirs)
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.account_not_found")
    # A paused connection asks nothing.
    await session.execute(
        text("UPDATE drive_account SET state = 'paused', pause_code = 'switch_off' WHERE id = :i"),
        {"i": linked_file.space_account},
    )
    before = len(state.requests())
    r = await people.bob.get(theirs)
    assert (r.status_code, r.json()["error"]["code"]) == (409, "drive.account_unavailable")
    assert r.json()["error"]["details"] == {"state": "paused"}
    assert len(state.requests()) == before


async def test_browsing_counts_with_the_details(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    link = await team_folder(people, linked_file, drive_google)
    monkeypatch.setattr(limit, "LIMIT", 2)
    assert (await people.carol.get(f"/api/drive/links/{linked_file.link['id']}")).status_code == 200
    assert (await people.carol.get(children(link["id"]))).status_code == 200
    before = len(drive_google.state.requests())
    r = await people.carol.get(children(link["id"]))
    assert (r.status_code, r.json()["error"]["code"]) == (429, "drive.limited")
    assert len(drive_google.state.requests()) == before


async def test_hostile_cursors_on_drive_lists(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    """Every cursor these lists cannot open answers 422 before anything is counted or
    asked; an empty one is the first page."""
    from tests.test_hostile_cursors import DRIVE_LISTS, HOSTILE, _list_endpoints  # noqa: PLC0415

    assert {p for p in _list_endpoints() if "{link_id}" in p or "/drive/accounts/" in p} == (
        DRIVE_LISTS
    )
    link = await team_folder(people, linked_file, drive_google)
    drive_google.state.add("root", "Meine Ablage", mime=FOLDER)  # Google's own alias
    paths = [
        children(link["id"]),
        browse(linked_file.space_account),
        "/api/drive/search",
    ]
    before = len(drive_google.state.requests())
    for path in paths:
        for name, cursor in HOSTILE.items():
            if name == "empty":
                continue
            r = await people.bob.get(path, params={"cursor": cursor, "q": "Quartal"})
            assert (r.status_code, r.json()["error"]["code"]) == (422, "validation_failed"), (
                path,
                name,
            )
    assert len(drive_google.state.requests()) == before
    for path in paths:
        first = await people.bob.get(path, params={"cursor": "", "q": "Quartal"})
        assert first.status_code == 200, path
