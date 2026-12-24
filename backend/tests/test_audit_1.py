"""Audit 1 (whole-app audit): what the fix waves of M5 rest left open or broke. Each test
fails at 0126f89 and names its finding."""

import types
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import SpaceRole
from app.modules.ai.models import AiPolicy
from app.modules.conversion import docling_child
from app.modules.conversion.docling_child import Pages
from app.modules.conversion.table_words import keep
from app.modules.drive.link_models import DriveLink
from app.modules.drive.sight import for_agents_sql
from app.modules.search import hybrid_repository, near_metrics
from app.modules.spaces.models import SpaceKind
from app.worker.indexing import LEASE
from tests.factories_dms import People
from tests.factories_drive import LinkedFile, linked_file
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
from tests.factories_index import Indexing
from tests.factories_near import hybrid, indexing, model_dir, model_loaded
from tests.factories_spaces import MakeSpace
from tests.factories_wiki import Wiki, new_page, publish
from tests.support.google_drive_stub import DriveStub
from tests.test_drive_takeover import attached, take
from tests.test_table_words import HALL, HEAD, KITCHEN, printed, seen, table, word

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "hybrid",
    "indexing",
    "linked_file",
    "model_dir",
    "model_loaded",
    "oauth_stub",
    "public_url",
]


def test_au1_1_exact_text_is_not_replaced_by_what_ocr_guessed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A slide saved as PDF: its title as real text on a photo that fills the page. Since
    MB5-3 such a page is read by OCR, and the file's own words stay only where OCR read
    fewer letters, never where it read as many wrong ones."""
    own = "Kündigungsfrist 14 Tage, Ansprechpartnerin Özlem"
    guessed = "Kundlgungsfr1st l4 Tage, Ansprechpartner1n Ozlern || ~ ;"
    document = types.SimpleNamespace(
        tables=[], export_to_markdown=lambda *, page_no, image_placeholder: guessed
    )
    read = types.SimpleNamespace(assembled=types.SimpleNamespace(elements=[]), document=document)
    converter = types.SimpleNamespace(convert=lambda path, *, page_range: read)
    pages = Pages([(True, 1, 1)], {1: own})
    monkeypatch.setattr(docling_child, "pdf_pages", lambda path, *, ocr: pages)
    monkeypatch.setattr(docling_child, "_pdf_converter", lambda models, *, ocr: converter)
    monkeypatch.setattr(docling_child, "_is_success", lambda result: True)
    found = docling_child.convert_pdf(tmp_path / "f.pdf", tmp_path, ocr=True)
    assert "Kündigungsfrist 14 Tage" in found.text


@pytest.mark.usefixtures("hybrid")
async def test_au1_2_long_texts_leave_places_for_others_beyond_ten_thousand_chunks(
    wiki: Wiki, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The index's way (more than `EXACT_MAX` chunks to see), everything in proportion:
    `WANTED` is `CANDIDATES`, as in production. The index gives `CANDIDATES * PER_SOURCE`
    chunks, all of one handbook; three stay, and nobody looks further."""
    ways: list[str] = []
    monkeypatch.setattr(near_metrics, "nearest", ways.append)
    monkeypatch.setattr(hybrid_repository, "EXACT_MAX", 0)
    monkeypatch.setattr(hybrid_repository, "CANDIDATES", 4)
    monkeypatch.setattr(hybrid_repository, "WANTED", 4)
    nearer = "Wieviel Urlaub steht neuen Kolleginnen? " * 40
    ids = []
    for title, content in (
        ("Handbuch", "\n\n".join([nearer] * 20)),
        ("Seite", "Neuen Kolleginnen steht Erholung zu."),
    ):
        page = await new_page(wiki.editor, wiki.space_id, title, content_md=content)
        ids.append((await publish(wiki.editor, page))["id"])
    r = await wiki.viewer.get(
        "/api/search", params={"q": "wieviel urlaub steht neuen kolleginnen zu", "types": "page"}
    )
    assert r.status_code == 200, r.text
    assert [hit["id"] for hit in r.json()["items"]] == ids, ways


async def test_au1_3_a_take_over_from_a_closed_space_locks_the_file_nowhere_else(
    people: People,
    linked_file: LinkedFile,
    drive_google: DriveStub,
    make_space: MakeSpace,
    session: AsyncSession,
) -> None:
    """The same file linked in a closed space and in an open one. Taking it over through
    the closed one locks the page made (MB5-4). Nobody locked the file: agents of the open
    space go on reading it there, as before the take-over."""
    closed = await attached(people, linked_file, drive_google, "f-n", "text/plain", content=b"N")
    south = await make_space(
        SpaceKind.TEAM, "Süd", members=[(people.users["alice"], SpaceRole.EDITOR)]
    )
    other = await take(people, closed, south.id)  # while still open: a link of its own there
    assert other.status_code == 201 and other.json()["page"]["no_ai"] is False
    linked_file.space.ai_policy = AiPolicy.NONE
    await session.flush()
    kept = other.json()["link"]["id"]
    for_agents = select(DriveLink.id).where(for_agents_sql(linked_file.space.org_id))
    assert kept in {str(i) for i in await session.scalars(for_agents)}
    assert (await take(people, closed, south.id)).status_code == 201
    assert kept in {str(i) for i in await session.scalars(for_agents)}


def test_au1_4_a_number_beside_a_text_of_several_lines_makes_no_row_of_its_own() -> None:
    """Numbers stand at the top of their row, the text beside them wraps: the lost number
    is no line between two rows, it lies within the height of the row it belongs to."""
    wrapped = [word("Küche mit", 1, 0), word("Essplatz und", 2, 0), word("Kammer", 3, 0)]
    lines = [*printed(HEAD), *wrapped, word("14,5", 1, 1), word("2,60", 1, 2)]
    lines += [word(t, 4, c) for c, t in enumerate(HALL)]
    cells = seen((0, HEAD), (1, ("Küche mit", "", "")), (4, HALL))
    whole = types.SimpleNamespace(l=66, t=334, r=140, b=394)
    cells[3].text, cells[3].bbox = "Küche mit Essplatz und Kammer", whole
    made, data = table(lines, cells, 3)
    behind = keep(made, data)
    assert data.num_rows == 3, (data.rows(), behind)
    assert KITCHEN[1:] == data.rows()[1][1:] or behind


async def test_au1_5_a_source_that_takes_the_worker_down_is_given_up(
    wiki: Wiki, indexing: Indexing, model_dir: Path
) -> None:
    """No memory for the model ends the process, not the call: nothing is counted, the
    generation never fails, and starting anew answers 409 for good."""
    await new_page(wiki.editor, wiki.space_id, "Seite", content_md="Urlaub")

    class Killed(BaseException):
        pass

    deaths: list[None] = []

    def die(*args: Any, **kwargs: Any) -> Any:
        deaths.append(None)
        raise Killed

    assert indexing.model is not None
    indexing.model.embed = die  # type: ignore[method-assign]
    for _ in range(40):
        try:
            await indexing.loop().round()
        except Killed:
            pass
        indexing.clock.advance(LEASE * 1.1)
    state = (await wiki.admin.get("/api/ai/embedding-index")).json()["generations"][0]
    assert state["state"] == "failed", (len(deaths), state)
