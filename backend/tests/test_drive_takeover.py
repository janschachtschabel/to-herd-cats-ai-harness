"""Taking a Drive file over as a page (plan M11 decision 10, task 6): a draft page,
copied at that moment, carrying a link to its source; Google Docs as Markdown, Sheets
as a table, Slides, text, Markdown and HTML; nothing else until a converter is
registered; a locked file makes a locked page."""

from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.conversion import tables
from app.modules.conversion.texts import Markdown
from app.modules.drive import takeover
from app.modules.drive.client import DriveClient
from app.modules.spaces.models import SpaceKind, SpaceRole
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
from tests.factories_spaces import MakeSpace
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

DOC = takeover.DOC
SHEET = takeover.SHEET
SLIDES = takeover.SLIDES


def page_of(link_id: str) -> str:
    return f"{LINKS}/{link_id}/page"


async def attached(
    people: People, files: LinkedFile, stub: DriveStub, file_id: str, mime: str, **kwargs: Any
) -> dict[str, Any]:
    """`file_id` (only alice's token opens it) attached to the ticket through her own
    connection."""
    stub.state.add(file_id, f"{file_id} Name", mime=mime, **kwargs)
    stub.state.only[file_id] = {files.alice_token}
    r = await people.alice.post(
        target_links("ticket", files.ticket["number"]),
        json={"account_id": files.alice_account, "file_id": file_id},
    )
    assert r.status_code == 201, r.text
    link: dict[str, Any] = r.json()
    return link


async def take(people: People, link: dict[str, Any], space_id: object, **body: Any) -> Any:
    return await people.alice.post(page_of(link["id"]), json={"space_id": str(space_id), **body})


async def test_a_google_doc_becomes_a_draft_page_linked_to_its_source(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, session: AsyncSession
) -> None:
    exports = {
        "text/markdown": b"# Planung\n\nErste **Zeile**.\n\n[i1]: <data:image/png;base64,AA>"
    }
    link = await attached(people, linked_file, drive_google, "g-doc", DOC, exports=exports)
    r = await take(people, link, linked_file.space.id)
    assert r.status_code == 201, r.text
    body = r.json()
    page = body["page"]
    assert (page["title"], page["status"], page["no_ai"]) == ("g-doc Name", "draft", False)
    assert page["content_md"] == "# Planung\n\nErste **Zeile**."  # no picture's data
    assert body["truncated"] is False
    # Google's export as Markdown, nothing downloaded.
    asked = [r for r in drive_google.state.requests() if r.path.endswith("/g-doc/export")]
    assert [r.query for r in asked] == [{"mimeType": "text/markdown"}]
    # The page carries a link to its source, through the connection that opened it.
    source = body["link"]
    assert (source["page_id"], source["file_id"]) == (page["id"], "g-doc")
    listed = await people.alice.get(target_links("page", page["id"]))
    assert [i["id"] for i in listed.json()["items"]] == [source["id"]]
    versions = await session.execute(
        text("SELECT source, number FROM page_version WHERE page_id = :p"), {"p": page["id"]}
    )
    assert [tuple(v) for v in versions] == [("import", 1)]
    audit = await session.scalar(
        text("SELECT details FROM audit_log WHERE action = 'drive.taken_over' AND target_id = :i"),
        {"i": link["id"]},
    )
    assert audit == {
        "page_id": page["id"],
        "space_id": str(linked_file.space.id),
        "link_id": source["id"],
        "no_ai": False,
    }


async def test_a_sheet_becomes_a_table_of_at_most_500_rows(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    rows = ["Monat,Umsatz|netto,Notiz"] + [f'{i},{i * 10},"a\nb"' for i in range(600)]
    csv = "\r\n".join(rows).encode()
    link = await attached(
        people, linked_file, drive_google, "g-sheet", SHEET, exports={"text/csv": csv}
    )
    r = await take(people, link, linked_file.space.id)
    assert r.status_code == 201, r.text
    lines = r.json()["page"]["content_md"].split("\n")
    assert lines[0] == "| Monat | Umsatz\\|netto | Notiz |"
    assert lines[1] == "| --- | --- | --- |"
    assert lines[2] == "| 0 | 0 | a b |"
    assert len(lines) == 2 + tables.MAX_ROWS and r.json()["truncated"] is True


async def test_slides_become_their_text(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    exports = {"text/plain": b"Folie 1\n* Punkt\n\nFolie 2"}
    link = await attached(people, linked_file, drive_google, "g-slides", SLIDES, exports=exports)
    r = await take(people, link, linked_file.space.id)
    assert r.status_code == 201, r.text
    assert r.json()["page"]["content_md"] == "Folie 1\\\n\\* Punkt\n\nFolie 2"


@pytest.mark.parametrize(
    ("mime", "content", "expected"),
    [
        (
            "text/plain",
            b"\xef\xbb\xbfZeile <b>1</b>\r\nZeile_2\x00\n\n# nicht",
            "Zeile &lt;b&gt;1&lt;/b&gt;\\\nZeile\\_2\n\n\\# nicht",
        ),
        ("text/markdown", b"# Titel\n\n- eins\n- zwei\n", "# Titel\n\n- eins\n- zwei"),
        ("text/html", b"<h1>Titel</h1><p>Ein <em>Satz</em>.</p>", "# Titel\n\nEin _Satz_."),
    ],
)
async def test_text_markdown_and_html_files_are_taken_over(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    mime: str,
    content: bytes,
    expected: str,
) -> None:
    link = await attached(people, linked_file, drive_google, "f-text", mime, content=content)
    r = await take(people, link, linked_file.space.id)
    assert r.status_code == 201, r.text
    assert r.json()["page"]["content_md"] == expected
    asked = [r for r in drive_google.state.requests() if r.query.get("alt") == "media"]
    assert len(asked) == 1


async def test_the_page_text_never_holds_raw_html(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    html = (
        b"<html><head><title>T</title><script>alert(1)</script><style>p{}</style></head>"
        b'<body onload="x()"><p onclick="y()">Hallo <a href="javascript:alert(2)">klick</a>'
        b' <a href="https://example.com/a">gut</a><img src="https://track.example/p.gif">'
        b"</p><iframe src='https://evil.example'></iframe><form><input value=1></form>"
        b"<p>&lt;script&gt;nein&lt;/script&gt;</p><!-- <b>kommentar</b> --></body></html>"
    )
    link = await attached(people, linked_file, drive_google, "f-html", "text/html", content=html)
    r = await take(people, link, linked_file.space.id)
    assert r.status_code == 201, r.text
    content = r.json()["page"]["content_md"]
    assert "[gut](<https://example.com/a>)" in content  # a link's destination, no markup
    content = content.replace("(<https://example.com/a>)", "")
    assert "<" not in content and ">" not in content
    for gone in ("alert", "javascript", "track.example", "evil.example", "onclick", "kommentar"):
        assert gone not in content
    assert "&lt;script&gt;nein" in content


async def test_a_pdf_answers_conversion_unavailable_until_a_converter_is_registered(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    link = linked_file.link  # a PDF only alice's connection opens
    before = len(drive_google.state.requests())
    r = await take(people, link, linked_file.space.id)
    assert (r.status_code, r.json()["error"]["code"]) == (422, "drive.conversion_unavailable")
    assert len(drive_google.state.requests()) == before  # judged before Google is asked
    # the shared register (plan M5 rest, decision 1), given back after the test
    converter = lambda data: Markdown(f"{len(data)} Bytes", False)  # noqa: E731
    monkeypatch.setitem(takeover.CONVERTERS, "application/pdf", converter)
    r = await take(people, link, linked_file.space.id)
    assert r.status_code == 201, r.text
    assert r.json()["page"]["content_md"] == "11 Bytes"


async def test_a_folder_is_no_page(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    from tests.support.google_drive_stub import FOLDER  # noqa: PLC0415

    link = await attached(people, linked_file, drive_google, "d-folder", FOLDER)
    r = await take(people, link, linked_file.space.id)
    assert (r.status_code, r.json()["error"]["code"]) == (422, "drive.conversion_unavailable")


async def test_taking_over_needs_page_create_and_drive_access(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, make_space: MakeSpace
) -> None:
    link = await attached(
        people, linked_file, drive_google, "f-note", "text/plain", content=b"Notiz"
    )
    space = str(linked_file.space.id)
    # carol reads the ticket but may not make pages.
    r = await people.carol.post(page_of(link["id"]), json={"space_id": space})
    assert r.status_code == 403
    # Whoever cannot read the link's target learns nothing of the link.
    r = await people.gast.post(page_of(link["id"]), json={"space_id": space})
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.link_not_found")
    # bob may make pages but no connection of his opens alice's file.
    r = await people.bob.post(page_of(link["id"]), json={"space_id": space})
    assert (r.status_code, r.json()["error"]["code"]) == (404, "drive.file_not_found")
    # A space where alice makes no pages: 403 before Google is asked.
    elsewhere = await make_space(
        SpaceKind.TEAM, "Lesend", members=[(people.users["alice"], SpaceRole.VIEWER)]
    )
    before = len(drive_google.state.requests())
    assert (await take(people, link, elsewhere.id)).status_code == 403
    assert len(drive_google.state.requests()) == before
    # A version that went no further left nothing behind.
    pages = await people.alice.get(f"/api/spaces/{space}/pages/tree")
    assert pages.json()["items"] == []


async def test_a_file_over_the_cap_is_refused(
    people: People, linked_file: LinkedFile, drive_google: DriveStub, monkeypatch: Any
) -> None:
    monkeypatch.setattr(get_settings(), "drive_read_max_bytes", 64 * 1024)
    big = b"x" * (64 * 1024 + 1)
    stored = await attached(people, linked_file, drive_google, "f-big", "text/plain", content=big)
    r = await take(people, stored, linked_file.space.id)
    assert (r.status_code, r.json()["error"]["code"]) == (413, "drive.file_too_large")
    downloads = [r for r in drive_google.state.requests() if r.query.get("alt") == "media"]
    assert downloads == []  # the size Google states is enough
    exported = await attached(
        people, linked_file, drive_google, "g-big", DOC, exports={"text/markdown": big}
    )
    r = await take(people, exported, linked_file.space.id)
    assert (r.status_code, r.json()["error"]["code"]) == (413, "drive.file_too_large")


async def test_google_is_asked_with_no_transaction_open(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    session: AsyncSession,
    monkeypatch: Any,
) -> None:
    open_at: list[bool] = []
    for name in ("get", "export"):
        original = getattr(DriveClient, name)

        async def noting(self: DriveClient, *args: Any, _o: Any = original, **kw: Any) -> Any:
            open_at.append(session.in_transaction())
            return await _o(self, *args, **kw)

        monkeypatch.setattr(DriveClient, name, noting)
    exports = {"text/markdown": b"Text"}
    link = await attached(people, linked_file, drive_google, "g-doc", DOC, exports=exports)
    open_at.clear()
    assert (await take(people, link, linked_file.space.id)).status_code == 201
    assert open_at == [False, False]


async def test_links_and_listings_say_whether_a_file_can_be_taken_over(
    people: People, linked_file: LinkedFile, drive_google: DriveStub
) -> None:
    """The interface keeps no copy of the register (review M11 R7-4): `convertible`
    comes with every link and every listed item."""
    from tests.support.google_drive_stub import FOLDER  # noqa: PLC0415

    assert linked_file.link["convertible"] is False  # a PDF, until M5 task 11
    doc = await attached(people, linked_file, drive_google, "f-doc", DOC)
    assert doc["convertible"] is True
    folder = await attached(people, linked_file, drive_google, "d-box", FOLDER)
    assert folder["convertible"] is False
    drive_google.state.add("f-in", "Notiz", mime="text/plain", parents=["d-box"])
    drive_google.state.add("f-pdf", "Scan", mime="application/pdf", parents=["d-box"])
    for file_id in ("f-in", "f-pdf"):
        drive_google.state.only[file_id] = {linked_file.alice_token}
    r = await people.alice.get(f"{LINKS}/{folder['id']}/children")
    assert r.status_code == 200, r.text
    found = {item["name"]: item["convertible"] for item in r.json()["items"]}
    assert found == {"Notiz": True, "Scan": False}
    r = await people.alice.get(target_links("ticket", linked_file.ticket["number"]))
    listed = {link["file_id"]: link["convertible"] for link in r.json()["items"]}
    assert listed[doc["file_id"]] is True and listed[linked_file.link["file_id"]] is False
