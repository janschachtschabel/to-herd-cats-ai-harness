"""Drive links (plan M11 decision 7, task 4): a file or folder attached to a page, a
ticket or a space shows its title, kind, type and Google link to whoever reads the
target, and its details only to whoever can open the file at Google through her own
connection, or the space's when the link came through it. Attaching: the space account
`test_drive_attaching.py`; the private path: `test_private_path_drive.py`."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive import limit
from app.modules.drive.link_models import DriveLink
from app.modules.spaces.models import SpaceKind, SpaceRole
from app.modules.wiki.models import Page
from tests.factories_dms import People
from tests.factories_drive import (
    LINKS,
    REPORT,
    REPORT_NAME,
    LinkedFile,
    linked_file,
    target_links,
)
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    audits,
    connect,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import new_page
from tests.support.clock import SettableClock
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

LINK_KEYS = {
    "id",
    "target",
    "page_id",
    "ticket_id",
    "space_id",
    "file_id",
    "title",
    "mime",
    "kind",
    "web_link",
    "no_ai",
    "locked_elsewhere",
    "via_space",
    "added_by_type",
    "added_by_id",
    "created_at",
    "version",
}


def _calls(stub: DriveStub) -> int:
    return sum(1 for r in stub.state.requests() if "/files" in r.path)


def _ticket_links(files: LinkedFile) -> str:
    return target_links("ticket", files.ticket["number"])


async def test_without_drive_access_a_link_shows_only_its_title(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    """Acceptance (a), its first part: carol reads tickets in the space and holds no
    connection; she gets the title, the kind, the type and the link, `access: false`,
    no size, no date, no owner; Google is never asked for her."""
    listed = (await people.carol.get(_ticket_links(linked_file))).json()["items"]
    assert len(listed) == 1
    shown = listed[0]
    assert set(shown) == LINK_KEYS
    assert (shown["title"], shown["kind"], shown["mime"]) == (
        REPORT_NAME,
        "file",
        "application/pdf",
    )
    assert shown["web_link"] == f"https://drive.google.com/file/d/{REPORT}/view"
    before = _calls(drive_google)
    r = await people.carol.get(f"{LINKS}/{shown['id']}")
    assert r.status_code == 200, r.text
    assert r.json() == {"link": shown, "access": False, "file": None}
    assert _calls(drive_google) == before  # no connection of hers: nothing asked


async def test_with_my_own_access_or_the_spaces_i_get_the_details(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    mine = (await people.alice.get(f"{LINKS}/{linked_file.link['id']}")).json()
    assert mine["access"] is True
    assert mine["file"]["name"] == REPORT_NAME
    assert (mine["file"]["size"], mine["file"]["is_folder"]) == (len(b"%PDF report"), False)
    assert mine["file"]["modified"] is not None
    # A file attached through the space's connection: every reader of the space with
    # `drive.read` gets its details through it.
    drive_google.state.add("f-plan", "Plan.txt", content=b"plan")
    drive_google.state.only["f-plan"] = {linked_file.space_token}
    made = await people.bob.post(
        _ticket_links(linked_file),
        json={"account_id": linked_file.space_account, "file_id": "f-plan"},
    )
    assert made.status_code == 201, made.text
    assert made.json()["via_space"] is True
    theirs = (await people.carol.get(f"{LINKS}/{made.json()['id']}")).json()
    assert theirs["access"] is True and theirs["file"]["name"] == "Plan.txt"


async def test_no_access_and_a_vanished_file_answer_alike(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    drive_app: object,
    oauth_stub: object,
) -> None:
    """Carol's own connection cannot open the file; later the file is gone for alice
    too: one body, one request each."""
    await connect(people.carol, oauth_stub, drive_app)  # type: ignore[arg-type]
    url = f"{LINKS}/{linked_file.link['id']}"
    before = _calls(drive_google)
    refused = await people.carol.get(url)
    refused_calls = _calls(drive_google) - before
    del drive_google.state.files[REPORT]
    before = _calls(drive_google)
    vanished = await people.alice.get(url)
    vanished_calls = _calls(drive_google) - before
    assert refused.status_code == vanished.status_code == 200
    assert refused.json() == vanished.json()
    assert refused.json()["access"] is False and refused.json()["file"] is None
    assert refused_calls == vanished_calls == 1


async def test_who_cannot_read_the_target_learns_nothing_of_the_link(
    people: People, linked_file: LinkedFile
) -> None:
    """Gast belongs to no space: the ticket's links are the ticket's 404; the link by id
    answers like an unknown id on every route."""
    r = await people.gast.get(_ticket_links(linked_file))
    assert (r.status_code, r.json()["error"]["code"]) == (404, "ticket.not_found")
    r = await people.gast.post(
        _ticket_links(linked_file), json={"account_id": str(uuid.uuid4()), "file_id": REPORT}
    )
    assert (r.status_code, r.json()["error"]["code"]) == (404, "ticket.not_found")
    for link_id in (linked_file.link["id"], str(uuid.uuid4())):
        url = f"{LINKS}/{link_id}"
        answers = [
            await people.gast.get(url),
            await people.gast.patch(url, json={"no_ai": True, "version": 1}),
            await people.gast.post(f"{url}/title", json={"version": 1}),
            await people.gast.delete(url),
        ]
        assert [(a.status_code, a.json()["error"]["code"]) for a in answers] == [
            (404, "drive.link_not_found")
        ] * 4


async def test_an_admin_never_reads_through_another_persons_account(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    before = len(drive_google.state.requests())
    found = (await people.admin.get(f"{LINKS}/{linked_file.link['id']}")).json()
    assert (found["access"], found["file"]) == (False, None)
    tokens = {r.headers.get("authorization", "") for r in drive_google.state.requests()[before:]}
    assert f"Bearer {linked_file.alice_token}" not in tokens


async def test_the_space_account_serves_only_links_made_through_it(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    """The report is open to the space's account too, but alice attached it through
    her own: carol (`drive.read`) is not served by the space's account."""
    drive_google.state.only[REPORT].add(linked_file.space_token)
    before = _calls(drive_google)
    found = (await people.carol.get(f"{LINKS}/{linked_file.link['id']}")).json()
    assert found["access"] is False
    assert _calls(drive_google) == before


async def test_opening_details_never_changes_the_title(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    drive_google.state.files[REPORT].name = "Umbenannt.pdf"
    found = (await people.alice.get(f"{LINKS}/{linked_file.link['id']}")).json()
    assert found["file"]["name"] == "Umbenannt.pdf"  # today's name, for her alone
    assert found["link"]["title"] == REPORT_NAME
    listed = (await people.alice.get(_ticket_links(linked_file))).json()["items"][0]
    assert (listed["title"], listed["version"]) == (REPORT_NAME, linked_file.link["version"])


async def test_refreshing_the_title_needs_the_targets_edit_right_access_and_a_fresh_version(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    drive_google.state.files[REPORT].name = "Bericht final.pdf"
    url = f"{LINKS}/{linked_file.link['id']}/title"
    version = linked_file.link["version"]
    r = await people.carol.post(url, json={"version": version})  # a viewer
    assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")
    r = await people.bob.post(url, json={"version": version})  # may edit, cannot open it
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    r = await people.alice.post(url, json={"version": version + 1})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "drive.link_version_conflict")
    r = await people.alice.post(url, json={"version": version})
    assert r.status_code == 200, r.text
    assert (r.json()["title"], r.json()["version"]) == ("Bericht final.pdf", version + 1)


async def test_the_lock_needs_drive_moderate_and_a_fresh_version(
    people: People, linked_file: LinkedFile, session: AsyncSession
) -> None:
    url = f"{LINKS}/{linked_file.link['id']}"
    version = linked_file.link["version"]
    r = await people.alice.patch(url, json={"no_ai": True, "version": version})  # an editor
    assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")
    r = await people.bob.patch(url, json={"no_ai": True, "version": version + 1})
    assert (r.status_code, r.json()["error"]["code"]) == (409, "drive.link_version_conflict")
    r = await people.bob.patch(url, json={"no_ai": True, "version": version})
    assert r.status_code == 200, r.text
    assert (r.json()["no_ai"], r.json()["version"]) == (True, version + 1)
    entry = (await audits(session, "drive.link_locked"))[-1]
    assert entry.details == {"no_ai": True, "space_id": str(linked_file.space.id)}


async def test_a_link_to_a_file_locked_elsewhere_says_so_without_saying_where(
    people: People,
    linked_file: LinkedFile,
    make_space: MakeSpace,
    session: AsyncSession,
) -> None:
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["alice"], SpaceRole.MODERATOR)]
    )
    page = await new_page(people.alice, south.id, "Ablage")
    r = await people.alice.post(
        target_links("page", page["id"]),
        json={"account_id": linked_file.alice_account, "file_id": REPORT},
    )
    assert r.status_code == 201, r.text
    elsewhere = r.json()
    url = _ticket_links(linked_file)
    shown = (await people.carol.get(url)).json()["items"][0]
    assert shown["locked_elsewhere"] is False
    locked = await people.alice.patch(
        f"{LINKS}/{elsewhere['id']}", json={"no_ai": True, "version": elsewhere["version"]}
    )
    assert locked.status_code == 200, locked.text
    shown = (await people.carol.get(url)).json()["items"][0]
    assert (shown["locked_elsewhere"], shown["no_ai"]) == (True, False)
    assert set(shown) == LINK_KEYS  # nothing says where
    # A link at a page locked for AI counts as locked too.
    unlocked = await people.alice.patch(
        f"{LINKS}/{elsewhere['id']}", json={"no_ai": False, "version": locked.json()["version"]}
    )
    assert unlocked.status_code == 200
    assert (await people.carol.get(url)).json()["items"][0]["locked_elsewhere"] is False
    await session.execute(update(Page).where(Page.id == uuid.UUID(page["id"])).values(no_ai=True))
    assert (await people.carol.get(url)).json()["items"][0]["locked_elsewhere"] is True
    own = (await people.alice.get(target_links("page", page["id"]))).json()["items"][0]
    assert own["locked_elsewhere"] is False  # its own page's lock is no "elsewhere"


async def test_the_web_link_is_built_from_the_checked_id(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    drive_google.state.add("d-akten", "Akten", mime="application/vnd.google-apps.folder")
    r = await people.alice.post(
        _ticket_links(linked_file),
        json={"account_id": linked_file.alice_account, "file_id": "d-akten"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["kind"] == "folder"
    assert r.json()["web_link"] == "https://drive.google.com/drive/folders/d-akten"
    before = len(drive_google.state.requests())
    for bad in ("../about", "a b", "x" * 129, "id?alt=media"):
        r = await people.alice.post(
            _ticket_links(linked_file),
            json={"account_id": linked_file.alice_account, "file_id": bad},
        )
        assert r.status_code == 422, bad
    assert len(drive_google.state.requests()) == before  # nothing reached Google


async def test_a_trashed_page_shows_no_links_and_a_purged_one_takes_them(
    people: People, linked_file: LinkedFile, session: AsyncSession
) -> None:
    page = await new_page(people.alice, linked_file.space.id, "Notizen")
    r = await people.alice.post(
        target_links("page", page["id"]),
        json={"account_id": linked_file.alice_account, "file_id": REPORT},
    )
    assert r.status_code == 201, r.text
    link_id = r.json()["id"]
    trashed = await people.bob.post(
        f"/api/pages/{page['id']}/trash", json={"version": page["version"]}
    )
    assert trashed.status_code == 204, trashed.text
    r = await people.alice.get(target_links("page", page["id"]))
    assert (r.status_code, r.json()["error"]["code"]) == (404, "page.not_found")
    r = await people.alice.get(f"{LINKS}/{link_id}")
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.link_not_found")
    purged = await people.admin.delete(f"/api/pages/{page['id']}")
    assert purged.status_code == 204, purged.text
    left = await session.scalar(select(DriveLink).where(DriveLink.id == uuid.UUID(link_id)))
    assert left is None


async def test_links_are_listed_in_pages_and_detached_by_who_edits(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    for n in range(3):
        drive_google.state.add(f"f-{n}", f"Datei {n}.txt")
        r = await people.alice.post(
            _ticket_links(linked_file),
            json={"account_id": linked_file.alice_account, "file_id": f"f-{n}"},
        )
        assert r.status_code == 201, r.text
    first = (await people.carol.get(_ticket_links(linked_file), params={"limit": 2})).json()
    rest = (
        await people.carol.get(
            _ticket_links(linked_file), params={"limit": 2, "cursor": first["next_cursor"]}
        )
    ).json()
    ids = [i["id"] for i in first["items"] + rest["items"]]
    assert len(set(ids)) == 4 and rest["next_cursor"] is None
    url = f"{LINKS}/{linked_file.link['id']}"
    r = await people.carol.delete(url)
    assert (r.status_code, r.json()["error"]["code"]) == (403, "auth.permission_denied")
    assert (await people.bob.delete(url)).status_code == 204
    assert (await people.bob.get(url)).status_code == 404
    again = await people.alice.post(
        _ticket_links(linked_file),
        json={"account_id": linked_file.alice_account, "file_id": "f-0"},
    )
    assert (again.status_code, again.json()["error"]["code"]) == (409, "drive.link_exists")


async def test_opening_details_is_counted_and_a_refusal_asks_nothing(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = SettableClock(datetime(2026, 12, 10, 9, 0, tzinfo=UTC))
    monkeypatch.setattr(limit, "LIMIT", 2)
    monkeypatch.setattr(limit, "LIMIT_CLOCK", clock)
    path = f"{LINKS}/{linked_file.link['id']}"
    for _ in range(2):
        assert (await people.alice.get(path)).status_code == 200
    asked = len(drive_google.state.requests())
    r = await people.alice.get(path)
    assert (r.status_code, r.json()["error"]["code"]) == (429, "drive.limited")
    assert int(r.headers["Retry-After"]) > 0
    assert len(drive_google.state.requests()) == asked
    assert (await people.carol.get(path)).status_code == 200  # her own count
    clock.advance(timedelta(minutes=10, seconds=1))
    assert (await people.alice.get(path)).status_code == 200
