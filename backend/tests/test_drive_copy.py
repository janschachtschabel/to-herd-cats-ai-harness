"""Copying a Drive file as an attachment of a page (plan M5 rest decision 12, task 9):
the bytes as Google holds them now, through the connection the take-over would use,
checked as every upload is (size, type by the content, virus scan), converted as every
attachment is; Google's own documents have no bytes to copy."""

from collections.abc import AsyncIterator
from typing import Any

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import virus_scan
from app.core.config import get_settings
from app.modules.drive import copying
from app.modules.drive.client import DriveClient
from app.modules.wiki.models import Attachment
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
from tests.support.clamd_stub import EICAR, ClamdStub
from tests.support.google_drive_stub import FOLDER, DriveStub
from tests.test_drive_takeover import DOC, SHEET, SLIDES, attached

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

PDF = "application/pdf"
PDF_BYTES = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF\n"


async def a_page(client: Any, space_id: object, title: str = "Akte") -> dict[str, Any]:
    r = await client.post(f"/api/spaces/{space_id}/pages", json={"title": title})
    assert r.status_code == 201, r.text
    found: dict[str, Any] = r.json()
    return found


async def copy(client: Any, link: dict[str, Any], page: dict[str, Any], **body: Any) -> Any:
    return await client.post(
        f"{LINKS}/{link['id']}/attachment", json={"page_id": page["id"], **body}
    )


def refused(answer: Any, status: int, code: str) -> None:
    assert (answer.status_code, answer.json()["error"]["code"]) == (status, code), answer.text


def downloads(stub: DriveStub) -> list[Any]:
    return [r for r in stub.state.requests() if r.query.get("alt") == "media"]


async def stored(session: AsyncSession) -> int:
    return int(await session.scalar(select(func.count()).select_from(Attachment)) or 0)


async def test_a_pdf_becomes_an_attachment_of_the_page(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    link = await attached(people, linked_file, drive_google, "f-pdf", PDF, content=PDF_BYTES)
    drive_google.state.files["f-pdf"].name = "Quartal 3.pdf"
    page = await a_page(people.alice, linked_file.space.id)
    r = await copy(people.alice, link, page)
    assert r.status_code == 201, r.text
    made = r.json()
    assert (made["page_id"], made["filename"], made["mime"]) == (page["id"], "Quartal 3.pdf", PDF)
    assert (made["size"], made["no_ai"]) == (len(PDF_BYTES), False)
    assert made["uploaded_by"] == {"type": "user", "id": str(people.users["alice"].id)}
    listed = await people.carol.get(f"/api/pages/{page['id']}/attachments")
    assert listed.status_code == 404  # a draft: a reader sees neither page nor file
    listed = await people.alice.get(f"/api/pages/{page['id']}/attachments")
    assert [i["id"] for i in listed.json()["items"]] == [made["id"]]
    got = await people.alice.get(f"/api/attachments/{made['id']}")
    assert got.content == PDF_BYTES
    # The copy is a file of the wiki: the page carries no link to its source.
    links = await people.alice.get(target_links("page", page["id"]))
    assert links.json()["items"] == []
    audit = await session.scalar(
        text("SELECT details FROM audit_log WHERE action = 'drive.copied' AND target_id = :i"),
        {"i": link["id"]},
    )
    assert audit == {
        "attachment_id": made["id"],
        "page_id": page["id"],
        "space_id": str(linked_file.space.id),
        "no_ai": False,
    }
    events = await session.scalars(
        text("SELECT payload FROM event_outbox WHERE type = 'attachment.uploaded'")
    )
    assert list(events) == [{"attachment_id": made["id"], "page_id": page["id"]}]


async def test_a_copied_text_file_waits_for_its_conversion(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    link = await attached(
        people, linked_file, drive_google, "f-txt", "text/plain", content=b"Notiz\n"
    )
    page = await a_page(people.alice, linked_file.space.id)
    r = await copy(people.alice, link, page)
    assert r.status_code == 201, r.text
    assert r.json()["conversion"]["state"] == "queued"


@pytest.mark.parametrize(
    ("name", "mime", "content", "expected"),
    [
        ("Quartalsbericht", PDF, PDF_BYTES, "Quartalsbericht.pdf"),  # Drive needs none
        ("Bericht v1.2", PDF, PDF_BYTES, "Bericht v1.2.pdf"),
        ("LIES.MD", "text/plain", b"# Hallo\n", "LIES.MD"),  # Google's word for Markdown
        ("a/b.txt", "text/plain", b"x", "a_b.txt"),
        ("n" * 300 + ".pdf", PDF, PDF_BYTES, "n" * 251 + ".pdf"),
        ("n" * 300, PDF, PDF_BYTES, "n" * 251 + ".pdf"),
        ("Roh.pdf", "application/octet-stream", PDF_BYTES, "Roh.pdf"),
    ],
)
async def test_the_copy_is_named_like_the_file_with_an_ending_that_fits(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    name: str,
    mime: str,
    content: bytes,
    expected: str,
) -> None:
    link = await attached(people, linked_file, drive_google, "f-n", mime, content=content)
    drive_google.state.files["f-n"].name = name
    r = await copy(people.alice, link, await a_page(people.alice, linked_file.space.id))
    assert r.status_code == 201, r.text
    assert r.json()["filename"] == expected


@pytest.mark.parametrize(
    "mime", [DOC, SHEET, SLIDES, "application/vnd.google-apps.shortcut", FOLDER]
)
async def test_what_has_no_bytes_is_refused_before_google_is_asked(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, mime: str
) -> None:
    link = await attached(people, linked_file, drive_google, "g-own", mime)
    page = await a_page(people.alice, linked_file.space.id)
    before = len(drive_google.state.requests())
    refused(await copy(people.alice, link, page), 422, "drive.copy_unavailable")
    assert len(drive_google.state.requests()) == before


async def test_links_and_listings_say_whether_a_file_can_be_copied(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    assert linked_file.link["copyable"] is True  # a PDF
    doc = await attached(people, linked_file, drive_google, "g-doc", DOC)
    assert doc["copyable"] is False
    folder = await attached(people, linked_file, drive_google, "d-box", FOLDER)
    assert folder["copyable"] is False
    for file_id, mime in (("g-in", DOC), ("f-in", PDF)):
        drive_google.state.add(file_id, file_id, mime=mime, parents=["d-box"])
        drive_google.state.only[file_id] = {linked_file.alice_token}
    r = await people.alice.get(f"{LINKS}/{folder['id']}/children")
    assert {i["name"]: i["copyable"] for i in r.json()["items"]} == {"g-in": False, "f-in": True}


async def test_a_file_over_the_attachment_cap_is_refused(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    link = await attached(
        people, linked_file, drive_google, "f-big", "text/plain", content=b"x" * 2001
    )
    page = await a_page(people.alice, linked_file.space.id)
    monkeypatch.setattr(get_settings(), "attachment_max_bytes", 2000)
    refused(await copy(people.alice, link, page), 413, "attachment.too_large")
    assert downloads(drive_google) == []  # the size Google states is enough
    drive_google.state.files["f-big"].content = b"x" * 2000  # the take-over's cap is another
    monkeypatch.setattr(get_settings(), "drive_read_max_bytes", 100)
    assert (await copy(people.alice, link, page)).status_code == 201
    # A file grown since Google said its size is counted as it comes.
    drive_google.state.huge = 1
    refused(await copy(people.alice, link, page), 413, "attachment.too_large")
    assert await stored(session) == 1


@pytest.mark.parametrize(
    ("name", "mime", "content", "code"),
    [
        ("Film.mp4", "video/mp4", b"\x00\x00\x00\x18ftypmp42", "attachment.type_not_allowed"),
        ("Bild.svg", "image/svg+xml", b"<svg></svg>", "attachment.type_not_allowed"),
        ("Scan.pdf", PDF, b"\x89PNG\r\n\x1a\n....", "attachment.type_mismatch"),
    ],
)
async def test_the_type_is_judged_by_the_content_as_for_every_upload(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    name: str,
    mime: str,
    content: bytes,
    code: str,
) -> None:
    link = await attached(people, linked_file, drive_google, "f-x", mime, content=content)
    drive_google.state.files["f-x"].name = name
    page = await a_page(people.alice, linked_file.space.id)
    refused(await copy(people.alice, link, page), 415, code)
    assert await stored(session) == 0


@pytest.fixture
async def clamd(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[ClamdStub]:
    stub = await ClamdStub().start()
    monkeypatch.setattr(get_settings(), "clamav_address", stub.address)
    yield stub
    await stub.stop()


async def test_an_infected_file_is_not_stored(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    clamd: ClamdStub,
) -> None:
    link = await attached(people, linked_file, drive_google, "f-bad", "text/plain", content=EICAR)
    page = await a_page(people.alice, linked_file.space.id)
    refused(await copy(people.alice, link, page), 422, "attachment.rejected_by_scan")
    assert (clamd.received, await stored(session)) == (1, 0)


async def test_nothing_is_held_open_while_google_or_the_scanner_answers(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    link = await attached(people, linked_file, drive_google, "f-pdf", PDF, content=PDF_BYTES)
    page = await a_page(people.alice, linked_file.space.id)
    open_at: list[tuple[str, bool]] = []
    for owner, name in ((DriveClient, "get"), (DriveClient, "download_to"), (virus_scan, "scan")):
        original = getattr(owner, name)

        async def noting(*args: Any, _o: Any = original, _n: str = name, **kw: Any) -> Any:
            open_at.append((_n, session.in_transaction()))
            return await _o(*args, **kw)

        monkeypatch.setattr(owner, name, noting)
    assert (await copy(people.alice, link, page)).status_code == 201
    assert open_at == [("get", False), ("download_to", False), ("scan", False)]


async def test_a_large_file_gets_more_time_than_a_look(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    """The download has a time of its own (`DOWNLOAD_SECONDS`); beyond it Google's
    failure is answered, nothing stored."""
    link = await attached(people, linked_file, drive_google, "f-pdf", PDF, content=PDF_BYTES)
    page = await a_page(people.alice, linked_file.space.id)
    monkeypatch.setattr(copying, "DOWNLOAD_SECONDS", 0.0)
    refused(await copy(people.alice, link, page), 502, "google.timeout")
