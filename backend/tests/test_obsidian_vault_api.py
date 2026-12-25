"""The vault a connected Obsidian reads and writes with its key (spec
2026-12-25-obsidian): one space, with the person's rights as they are now, every entry
at a version, and nothing of any other space."""

import hashlib
import uuid

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import SpaceRole
from tests.factories_obsidian import Connected, Plugin, code_of, connect, connected
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page, publish

__all__ = ["connected"]

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 40


async def test_the_vault_says_what_it_is(connected: Connected) -> None:
    found = (await connected.plugin.call("GET")).json()
    assert found["space"] == {"id": str(connected.space.id), "name": connected.space.name}
    assert found["can_write"] is True and found["max_file_bytes"] > 0
    before = found["state"]
    assert (await connected.plugin.call("GET")).json()["state"] == before
    await connected.plugin.note("Neu.md", "Text")
    assert (await connected.plugin.call("GET")).json()["state"] != before


async def test_entries_are_paged_with_the_state_they_belong_to(connected: Connected) -> None:
    for name in ("B.md", "A.md", "A/C.md"):
        await connected.plugin.note(name, name)
    await connected.plugin.file("Bilder/x.png", PNG)
    state = (await connected.plugin.call("GET")).json()["state"]
    seen, cursor = [], None
    for _ in range(4):
        params = {"limit": 1} | ({"cursor": cursor} if cursor else {})
        page = (await connected.plugin.call("GET", "/entries", params=params)).json()
        assert page["state"] == state
        seen += [(e["kind"], e["path"]) for e in page["items"]]
        cursor = page["next_cursor"]
    assert cursor is None
    assert seen == [
        ("note", "A.md"),
        ("note", "A/C.md"),
        ("note", "B.md"),
        ("file", "Bilder/x.png"),
    ]


async def test_a_note_goes_up_comes_back_and_becomes_a_page(connected: Connected) -> None:
    made = await connected.plugin.note("Projekt/Plan.md", "---\nstand: offen\n---\nHallo")
    assert made["path"] == "Projekt/Plan.md" and made["kind"] == "note"
    page = (await connected.person.get(f"/api/pages/{made['id']}")).json()
    assert page["title"] == "Plan" and "Hallo" in page["content_md"]
    back = await connected.plugin.call("GET", f"/notes/{made['id']}")
    assert back.status_code == 200 and back.headers["Cache-Control"] == "no-store"
    assert back.json()["entry"] == made
    assert "stand: offen" in back.json()["text"] and "Hallo" in back.json()["text"]


async def test_a_changed_note_needs_the_version_it_was_read_at(connected: Connected) -> None:
    made = await connected.plugin.note("N.md", "eins")
    known = {"id": made["id"], "version": made["version"]}
    second = await connected.plugin.note("N.md", "zwei", **known)
    assert second["version"] > made["version"]
    stale = await connected.plugin.call(
        "PUT", "/notes", json={"path": "N.md", "text": "drei", **known}
    )
    assert code_of(stale) == (409, "page.version_conflict")
    taken = await connected.plugin.call("PUT", "/notes", json={"path": "N.md", "text": "x"})
    assert code_of(taken) == (409, "vault.path_taken")
    half = {"path": "N.md", "text": "x", "id": made["id"]}
    assert (await connected.plugin.call("PUT", "/notes", json=half)).status_code == 422


async def test_notes_move_and_go(connected: Connected) -> None:
    made = await connected.plugin.note("Alt.md", "x")
    moved = await connected.plugin.call(
        "POST", f"/notes/{made['id']}/move", json={"path": "A/Neu.md", "version": made["version"]}
    )
    assert moved.status_code == 200 and moved.json()["path"] == "A/Neu.md"
    version = moved.json()["version"]
    stale = await connected.plugin.call(
        "DELETE", f"/notes/{made['id']}", params={"version": version - 1}
    )
    assert code_of(stale) == (409, "page.version_conflict")
    gone = await connected.plugin.call(
        "DELETE", f"/notes/{made['id']}", params={"version": version}
    )
    assert gone.status_code == 204 and await connected.plugin.entries() == {}


async def test_files_go_up_come_back_change_move_and_go(connected: Connected) -> None:
    call = connected.plugin.call
    made = await connected.plugin.file("Bilder/x.png", PNG)
    assert made["sha256"] == hashlib.sha256(PNG).hexdigest() and made["size"] == len(PNG)
    back = await call("GET", f"/files/{made['id']}")
    assert back.content == PNG and back.headers["X-Content-Type-Options"] == "nosniff"
    assert back.headers["Content-Disposition"].startswith("attachment")
    changed = await connected.plugin.file(
        "Bilder/x.png", PNG + b"!", id=made["id"], version=made["version"]
    )
    assert changed["id"] == made["id"] and changed["sha256"] != made["sha256"]
    r = await call(
        "PUT",
        "/files",
        params={"path": "Bilder/x.png", "id": made["id"], "version": made["version"]},
        content=PNG,
    )
    assert code_of(r) == (409, "attachment.version_conflict")
    moved = await call(
        "POST",
        f"/files/{made['id']}/move",
        json={"path": "y.png", "version": changed["version"]},
    )
    assert moved.json()["path"] == "y.png"
    params = {"version": moved.json()["version"]}
    assert (await call("DELETE", f"/files/{made['id']}", params=params)).status_code == 204
    assert await connected.plugin.entries() == {}


async def test_a_key_opens_its_own_space_alone(
    connected: Connected, make_space: MakeSpace, session: AsyncSession
) -> None:
    me = connected.wiki.users["moderator"]
    other = await make_space("team", members=[(me, "admin")])
    page = await publish(connected.person, await new_page(connected.person, other.id, "Fremd"))
    second = await connect(connected.person, other.id)
    theirs = Plugin(connected.plugin.client, second["secret"])
    file = await theirs.file("f.png", PNG)
    assert await connected.plugin.entries() == {}
    call = connected.plugin.call
    for id_ in (page["id"], str(uuid.uuid4())):
        note = {"path": "Fremd.md", "text": "x", "id": id_, "version": page["version"]}
        move = {"path": "Neu.md", "version": page["version"]}
        params = {"version": page["version"]}
        for r in (
            await call("GET", f"/notes/{id_}"),
            await call("PUT", "/notes", json=note),
            await call("POST", f"/notes/{id_}/move", json=move),
            await call("DELETE", f"/notes/{id_}", params=params),
        ):
            assert code_of(r) == (404, "page.not_found")
    for id_ in (file["id"], str(uuid.uuid4())):
        params = {"version": 1}
        for r in (
            await call("GET", f"/files/{id_}"),
            await call("POST", f"/files/{id_}/move", json={"path": "n.png", "version": 1}),
            await call("DELETE", f"/files/{id_}", params=params),
            await call("PUT", "/files", params={"path": "f.png", "id": id_, **params}, content=PNG),
        ):
            assert code_of(r) == (404, "attachment.not_found")


async def test_the_rights_are_the_persons_as_they_are_now(
    connected: Connected, owner: AsyncClient
) -> None:
    made = await connected.plugin.note("N.md", "x")
    me = connected.wiki.users["moderator"]
    members = f"/api/spaces/{connected.space.id}/members"

    body = {"member_type": "user", "member_id": str(me.id), "role": SpaceRole.VIEWER.value}
    assert (await owner.put(members, json=body)).is_success
    assert (await connected.plugin.call("GET")).json()["can_write"] is False
    assert set(await connected.plugin.entries()) == {"N.md"}
    r = await connected.plugin.call("PUT", "/notes", json={"path": "M.md", "text": "x"})
    assert code_of(r) == (403, "auth.permission_denied")
    r = await connected.plugin.call(
        "DELETE", f"/notes/{made['id']}", params={"version": made["version"]}
    )
    assert code_of(r) == (403, "auth.permission_denied")


async def test_a_space_one_left_is_closed_not_empty(
    connected: Connected, owner: AsyncClient
) -> None:
    """The vault must be able to tell "nothing there" from "not yours any more": it
    deletes nothing for the second."""
    made = await connected.plugin.note("N.md", "x")
    me = connected.wiki.users["moderator"]
    members = f"/api/spaces/{connected.space.id}/members"
    assert (await owner.delete(f"{members}/user/{me.id}")).is_success
    for path in ("", "/entries", f"/notes/{made['id']}"):
        r = await connected.plugin.call("GET", path)
        assert code_of(r) == (403, "obsidian.space_closed")
    # An admin's reach is no way back in either.
    r = await owner.patch(
        f"/api/admin/users/{me.id}", json={"system_role": "admin", "version": me.version}
    )
    assert r.is_success, r.text
    assert code_of(await connected.plugin.call("GET")) == (403, "obsidian.space_closed")


async def test_hostile_cursors_on_the_entries(connected: Connected) -> None:
    from tests.test_hostile_cursors import HOSTILE, VAULT_LISTS, _list_endpoints  # noqa: PLC0415

    assert {p for p in _list_endpoints() if "/obsidian/vault" in p} == VAULT_LISTS
    for name, cursor in HOSTILE.items():
        r = await connected.plugin.call("GET", "/entries", params={"cursor": cursor})
        if name == "empty":
            assert r.status_code == 200, r.text
            continue
        assert code_of(r) == (422, "validation_failed"), name


async def test_writes_need_the_header_every_write_needs(connected: Connected) -> None:
    r = await connected.plugin.call(
        "PUT",
        "/notes",
        json={"path": "N.md", "text": "x"},
        headers={"X-Requested-With": ""},
    )
    assert code_of(r) == (403, "auth.csrf")


async def test_a_written_note_says_the_hash_of_what_the_app_holds(connected: Connected) -> None:
    """The app may write a note otherwise than it came; the plugin tells its own content's
    way back from somebody's change by this hash. The list leaves it out: a note's text
    is read for it."""
    plugin = connected.plugin

    async def held(note_id: str) -> str:
        text = (await plugin.call("GET", f"/notes/{note_id}")).json()["text"]
        return hashlib.sha256(text.encode()).hexdigest()

    made = await plugin.note("A.md", "---\nTags: [x]\n---\nText   ")
    assert made["sha256"] == await held(made["id"])
    body = {"path": "Neu/B.md", "version": made["version"]}
    moved = (await plugin.call("POST", f"/notes/{made['id']}/move", json=body)).json()
    assert moved["path"] == "Neu/B.md" and moved["sha256"] == await held(made["id"])
    listed = (await plugin.call("GET", "/entries")).json()["items"]
    assert [e["sha256"] for e in listed] == [None]
