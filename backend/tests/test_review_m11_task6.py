"""Proofs for the review of M11 task 6 (a Drive file taken over as a page) and the
re-check of the task 5 fix wave; each fails at `c5b6c17`.

- R6-1: a folder locked for AI above the file taken over leaves the page unlocked
  unless that folder is the very link the take-over goes through (I8; `docs/DRIVE.md`
  promises "ein gesperrter Ordner über ihr").
- R6-2: a text file's lines keep Markdown's block marks (`---`, `- `, `1. `), though
  `texts.py` says plain text "marks nothing up".
- RC5-1: a whole account's browsing tells a connection Google refuses and then rolls
  the telling back with its 409 (the ruling on R5-1: told in its own transaction,
  committed).
"""

from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.conversion import texts
from app.modules.drive import browse
from tests.factories_dms import People
from tests.factories_drive import LINKS, LinkedFile, linked_file, target_links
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
from tests.support.google_drive_stub import DriveStub
from tests.test_drive_browse import team_folder
from tests.test_drive_takeover import take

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


async def _linked_and_locked(people: People, files: LinkedFile, file_id: str) -> None:
    """bob (the moderator) links `file_id` to a page through the space's connection
    and locks that link for AI."""
    r = await people.bob.post(f"/api/spaces/{files.space.id}/pages", json={"title": "Gesperrt"})
    assert r.status_code == 201, r.text
    r = await people.bob.post(
        target_links("page", r.json()["id"]),
        json={"account_id": files.space_account, "file_id": file_id},
    )
    assert r.status_code == 201, r.text
    link: dict[str, Any] = r.json()
    r = await people.bob.patch(
        f"{LINKS}/{link['id']}", json={"no_ai": True, "version": link["version"]}
    )
    assert r.status_code == 200, r.text


async def test_a_locked_folder_between_the_link_and_the_file_locks_the_page(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link = await team_folder(people, linked_file, drive_google)  # `d-team`, not locked
    drive_google.state.files["f-deep"].content = b"Inhalt"
    await _linked_and_locked(people, linked_file, "d-sub")  # holds `f-deep`
    r = await take(people, link, linked_file.space.id, file_id="f-deep")
    assert r.status_code == 201, r.text
    assert r.json()["page"]["no_ai"] is True


async def test_a_locked_folder_above_a_linked_file_locks_the_page(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    await team_folder(people, linked_file, drive_google)
    drive_google.state.files["f-in"].content = b"Inhalt"
    r = await people.bob.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.space_account, "file_id": "f-in"},
    )
    assert r.status_code == 201, r.text
    await _linked_and_locked(people, linked_file, "d-team")  # the folder `f-in` lies in
    r = await take(people, r.json(), linked_file.space.id)
    assert r.status_code == 201, r.text
    assert r.json()["page"]["no_ai"] is True


def test_plain_text_keeps_no_block_marks() -> None:
    # CommonMark: a paragraph followed by `---` is a heading, `- x` a list item,
    # `1. x` an ordered one; the hard break's backslash becomes the heading's text.
    assert "\n---" not in texts.from_text(b"Titel\n---\n").text
    assert not texts.from_text(b"- kein Punkt").text.startswith("- ")
    assert not texts.from_text(b"1. keine Liste").text.startswith("1. ")


async def test_a_refused_account_stays_told_after_browsing_it(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The request ends in a 409, which `get_session` rolls back: what was told stays
    only if it was committed before the error left (the test session's savepoint is
    gone after the first commit, so the order of the calls is what shows it)."""
    order: list[str] = []
    commit, tell = session.commit, browse.tell_refused

    async def committing() -> None:
        order.append("commit")
        await commit()

    async def telling(*args: Any) -> None:
        order.append("tell")
        await tell(*args)

    monkeypatch.setattr(session, "commit", committing)
    monkeypatch.setattr(browse, "tell_refused", telling)
    drive_google.state.fail(403, "insufficientPermissions")
    r = await people.alice.get(f"/api/drive/accounts/{linked_file.alice_account}/browse")
    assert (r.status_code, r.json()["error"]["code"]) == (409, "drive.account_unavailable")
    assert r.json()["error"]["details"]["state"] == "needs_reconnect"
    assert "tell" in order
    assert order[-1] == "commit", order  # nothing commits what was told
