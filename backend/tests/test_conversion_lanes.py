"""The two lanes of the conversion (plan M5 rest, decision 12, task 8; spec 2026-12-30):
text, Markdown, CSV and HTML in the lane `text` of the ordinary worker; PDF, DOCX, XLSX
and PPTX there too, or in the lane `docling` while HERD_CONVERT_DOCLING is on. The
ordinary worker never takes a row of the other lane, and a changed switch moves what
waits."""

import uuid
from collections.abc import Iterator
from datetime import timedelta

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.models_base import utcnow
from app.modules.conversion import documents
from app.modules.conversion.documents import DOCUMENTS
from app.modules.conversion.lanes import CONVERTIBLE, DOCUMENT_TYPES, Lane, lane_of
from app.modules.conversion.registry import IN_A_CHILD
from app.modules.wiki import filetypes
from app.modules.wiki.conversion_gauges import (
    conversion_gauges,
    conversion_lag_held,
    update_conversion_gauges,
)
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.modules.wiki.conversion_repository import ConversionRepository
from app.worker.conversion import ConversionLoop
from app.worker.due import DueLoop
from tests.factories_conversion import conversion_of, uploaded
from tests.factories_mail_loop import Beside
from tests.factories_wiki import Wiki, new_page
from tests.support.clock import SettableClock
from tests.support.documents import cell, docx, para, pdf, pptx, protected_pdf, shape, xlsx

FILES = {
    "bericht.pdf": pdf([["Quartalsbericht"]]),
    "brief.docx": docx(para("Sehr geehrte Damen")),
    "zahlen.xlsx": xlsx([("Umsatz", "visible", f"<row>{cell('A1', '42')}</row>")]),
    "folien.pptx": pptx([shape([("Willkommen", 0)], "title")]),
}
PDF = FILES["bericht.pdf"]


@pytest.fixture
def switch(monkeypatch: pytest.MonkeyPatch) -> Iterator[pytest.MonkeyPatch]:
    """HERD_CONVERT_DOCLING on."""
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    yield monkeypatch


@pytest.fixture
def clock() -> SettableClock:
    return SettableClock(utcnow() + timedelta(hours=1))


async def _uploads(wiki: Wiki, files: dict[str, bytes]) -> dict[str, dict[str, object]]:
    page = await new_page(wiki.editor, wiki.space_id, f"Bahn {uuid.uuid4().hex[:6]}")
    return {name: await uploaded(wiki.editor, page, name, data) for name, data in files.items()}


def test_the_types_of_each_lane() -> None:
    office = {filetypes.DOCX.mime, filetypes.XLSX.mime, filetypes.PPTX.mime}
    assert {filetypes.PDF.mime} | office == DOCUMENT_TYPES == set(DOCUMENTS)
    assert not DOCUMENT_TYPES & IN_A_CHILD
    assert IN_A_CHILD | DOCUMENT_TYPES == CONVERTIBLE
    for docling, lane in ((False, Lane.TEXT), (True, Lane.DOCLING)):
        assert {lane_of(mime, docling=docling) for mime in DOCUMENT_TYPES} == {lane}
        assert lane_of("text/csv", docling=docling) is Lane.TEXT
        assert lane_of("image/png", docling=docling) is None


def test_the_switch_is_off_by_default() -> None:
    assert type(get_settings()).model_fields["convert_docling"].default is False


def _loop(session: AsyncSession, clock: SettableClock) -> ConversionLoop:
    return ConversionLoop(Beside(session), clock=clock, paused=lambda: False)  # type: ignore[arg-type]


async def _converted(
    session: AsyncSession, clock: SettableClock, attachment_id: object
) -> AttachmentConversion:
    while await _loop(session, clock).round():
        pass
    row = await conversion_of(session, str(attachment_id))
    assert row is not None
    return row


async def test_without_the_switch_the_ordinary_worker_reads_pdf_and_office_files(
    wiki: Wiki, session: AsyncSession, clock: SettableClock
) -> None:
    said = ("Quartalsbericht", "Sehr geehrte Damen", "42", "## Willkommen")
    for body, words in zip((await _uploads(wiki, FILES)).values(), said, strict=True):
        row = await _converted(session, clock, body["id"])
        assert (row.state, row.lane, row.error_code) == (ConversionState.DONE, Lane.TEXT, None)
        shown = (await wiki.editor.get(f"/api/attachments/{body['id']}/markdown")).json()
        assert words in shown["markdown"] and shown["truncated"] is False


async def test_a_file_that_asks_for_a_password_says_so(
    wiki: Wiki, session: AsyncSession, clock: SettableClock
) -> None:
    body = (await _uploads(wiki, {"geheim.pdf": protected_pdf("sesam")}))["geheim.pdf"]
    row = await _converted(session, clock, body["id"])
    assert (row.state, row.error_code) == (ConversionState.FAILED, "conversion.protected")


async def test_a_document_may_be_larger_than_a_text(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "convert_max_bytes", 100)
    files = {"bericht.pdf": PDF, "lang.txt": b"wort " * 50}
    made = await _uploads(wiki, files)
    assert (await _converted(session, clock, made["bericht.pdf"]["id"])).state == "done"
    text = await _converted(session, clock, made["lang.txt"]["id"])
    assert text.error_code == "conversion.too_large"
    monkeypatch.setattr(documents, "MAX_BYTES", 100)
    late = (await _uploads(wiki, {"zwei.pdf": PDF}))["zwei.pdf"]
    assert (await _converted(session, clock, late["id"])).error_code == "conversion.too_large"


async def test_with_the_switch_each_is_queued_in_its_lane(
    wiki: Wiki, session: AsyncSession, switch: pytest.MonkeyPatch
) -> None:
    bodies = await _uploads(wiki, {**FILES, "lies.txt": b"Hallo\n"})
    for name, body in bodies.items():
        row = await conversion_of(session, str(body["id"]))
        assert row is not None and row.state == ConversionState.QUEUED
        assert row.lane == (Lane.TEXT if name == "lies.txt" else Lane.DOCLING), name


async def test_the_ordinary_worker_never_takes_the_other_lane(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, switch: pytest.MonkeyPatch
) -> None:
    pdf = (await _uploads(wiki, {"bericht.pdf": PDF}))["bericht.pdf"]["id"]
    csv = (await _uploads(wiki, {"zahlen.csv": b"a,b\n1,2\n"}))["zahlen.csv"]["id"]
    loop = ConversionLoop(Beside(session), clock=clock, paused=lambda: False)  # type: ignore[arg-type]
    while await loop.round():
        pass
    waiting, converted = (
        await conversion_of(session, str(pdf)),
        await conversion_of(session, str(csv)),
    )
    assert converted is not None and converted.state == ConversionState.DONE
    assert waiting is not None and waiting.state == ConversionState.QUEUED
    assert (waiting.version, waiting.attempts, waiting.leased_until) == (1, 0, None)


async def test_switched_on_the_backfill_queues_older_files_in_their_lane(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    bodies = await _uploads(wiki, {**FILES, "lies.txt": b"Hallo\n"})
    await session.execute(delete(AttachmentConversion))
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    assert await DueLoop(Beside(session), clock=clock).backfill_conversions() == 5  # type: ignore[arg-type]
    for name, body in bodies.items():
        row = await conversion_of(session, str(body["id"]))
        assert row is not None and row.next_attempt_at == clock.now()
        assert row.lane == (Lane.TEXT if name == "lies.txt" else Lane.DOCLING), name


async def _cleanup(session: AsyncSession, clock: SettableClock) -> int:
    return await DueLoop(Beside(session), clock=clock).backfill_conversions()  # type: ignore[arg-type]


async def test_switched_off_the_worker_takes_what_waited_for_the_service(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    body = (await _uploads(wiki, {"bericht.pdf": PDF}))["bericht.pdf"]
    monkeypatch.setattr(get_settings(), "convert_docling", False)
    await _cleanup(session, clock)
    session.expire_all()
    row = await _converted(session, clock, body["id"])
    assert (row.state, row.lane) == (ConversionState.DONE, Lane.TEXT)


async def test_switched_on_the_service_takes_what_the_worker_could_not_read_once(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"scan.pdf": pdf([[]], picture=True), "bericht.pdf": PDF, "leer.txt": b" "}
    made = {name: body["id"] for name, body in (await _uploads(wiki, files)).items()}
    assert (await _converted(session, clock, made["scan.pdf"])).error_code == "conversion.empty"
    monkeypatch.setattr(get_settings(), "convert_docling", True)

    async def rows() -> dict[str, tuple[str, str]]:
        await _cleanup(session, clock)
        session.expire_all()
        found = {name: await conversion_of(session, str(id_)) for name, id_ in made.items()}
        return {name: (row.state, row.lane) for name, row in found.items() if row is not None}

    others = {"bericht.pdf": ("done", "text"), "leer.txt": ("failed", "text")}
    assert await rows() == {"scan.pdf": ("queued", "docling"), **others}
    row = await conversion_of(session, str(made["scan.pdf"]))
    assert row is not None and (row.error_code, row.attempts) == (None, 0)
    row.state, row.error_code, row.converted_at = "failed", "conversion.empty", utcnow()  # type: ignore[assignment]
    await session.flush()
    assert await rows() == {"scan.pdf": ("failed", "docling"), **others}


async def test_switched_on_the_service_takes_what_waits_and_what_was_read_in_part(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"teils.pdf": pdf([["Text"], []], picture=True), "wartet.pdf": PDF}
    made = {name: body["id"] for name, body in (await _uploads(wiki, files)).items()}
    part = await _converted(session, clock, made["teils.pdf"])
    assert (part.state, part.truncated) == (ConversionState.DONE, True)
    waiting = await conversion_of(session, str(made["wartet.pdf"]))
    assert waiting is not None
    waiting.state, waiting.markdown, waiting.converted_at = "queued", None, None  # type: ignore[assignment]
    waiting.leased_until = clock.now() + timedelta(minutes=1)
    await session.flush()
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    await _cleanup(session, clock)
    session.expire_all()
    moved = await conversion_of(session, str(made["teils.pdf"]))
    held = await conversion_of(session, str(made["wartet.pdf"]))
    assert moved is not None and (moved.state, moved.lane) == ("queued", "docling")
    assert moved.truncated is False
    assert held is not None and held.lane == "text"  # the worker is reading it
    clock.advance(timedelta(hours=2))
    await _cleanup(session, clock)
    session.expire_all()
    held = await conversion_of(session, str(made["wartet.pdf"]))
    assert held is not None and (held.state, held.lane) == ("queued", "docling")


async def test_a_waiting_docling_file_is_no_lag_of_the_worker(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, switch: pytest.MonkeyPatch
) -> None:
    await _uploads(wiki, {"bericht.pdf": PDF})
    await update_conversion_gauges(session, clock.now())
    assert conversion_gauges().backlog._value.get() == 0
    assert conversion_gauges().lag._value.get() == 0
    assert await ConversionRepository(session).backlog(Lane.DOCLING) == 1
    # It has gauges of its own, which every worker reads: one says a role is missing.
    assert conversion_gauges().docling_backlog._value.get() == 1
    assert conversion_gauges().docling_lag._value.get() > 0
    conversion_lag_held()
    assert conversion_gauges().docling_lag._value.get() == 0


async def test_the_database_knows_the_two_lanes_and_text_by_default(
    wiki: Wiki, session: AsyncSession
) -> None:
    body = (await _uploads(wiki, {"lies.txt": b"Hallo\n"}))["lies.txt"]
    await session.execute(delete(AttachmentConversion))
    # As a process of the release before writes it: without the column.
    insert = text(
        "INSERT INTO attachment_conversion (attachment_id, org_id, state, next_attempt_at)"
        " SELECT id, org_id, 'queued', now() FROM attachment WHERE id = :id"
    )
    await session.execute(insert, {"id": uuid.UUID(str(body["id"]))})
    assert await session.scalar(select(func.min(AttachmentConversion.lane))) == "text"
    with pytest.raises(IntegrityError):
        async with session.begin_nested():
            await session.execute(text("UPDATE attachment_conversion SET lane = 'ocr'"))
