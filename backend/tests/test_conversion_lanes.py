"""The two lanes of the conversion (plan M5 rest, decision 12, task 8): text, Markdown,
CSV and HTML in the lane `text` of the ordinary worker; PDF, DOCX, XLSX and PPTX in the
lane `docling`, and only while HERD_CONVERT_DOCLING is on. Off: no row, no state, no
error. The ordinary worker never takes a row of the other lane."""

import io
import uuid
import zipfile
from collections.abc import Iterator
from datetime import timedelta

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.models_base import utcnow
from app.modules.conversion.lanes import DOCLING_TYPES, Lane, lane_of, types_of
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

PDF = b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n1 0 obj\n<<>>\nendobj\n"


def _office(part: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as made:
        made.writestr("[Content_Types].xml", "<Types/>")
        made.writestr(part, "<x/>")
    return buffer.getvalue()


FILES = {
    "bericht.pdf": PDF,
    "brief.docx": _office("word/document.xml"),
    "zahlen.xlsx": _office("xl/workbook.xml"),
    "folien.pptx": _office("ppt/presentation.xml"),
}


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
    assert {filetypes.PDF.mime} | office == DOCLING_TYPES
    assert not DOCLING_TYPES & IN_A_CHILD
    assert types_of(docling=False) == IN_A_CHILD
    assert types_of(docling=True) == IN_A_CHILD | DOCLING_TYPES
    assert lane_of("text/csv") is Lane.TEXT and lane_of("application/pdf") is Lane.DOCLING
    assert lane_of("image/png") is None


def test_the_switch_is_off_by_default() -> None:
    assert type(get_settings()).model_fields["convert_docling"].default is False


async def test_without_the_switch_a_pdf_or_office_file_has_no_state(
    wiki: Wiki, session: AsyncSession, clock: SettableClock
) -> None:
    """Acceptance (c): no row, no state, no error, now or by the backfill."""
    for body in (await _uploads(wiki, FILES)).values():
        assert body["conversion"] is None
        assert await conversion_of(session, str(body["id"])) is None
        r = await wiki.editor.get(f"/api/attachments/{body['id']}/markdown")
        assert r.status_code == 404
        assert r.json()["error"]["code"] == "attachment.not_convertible"
    assert await DueLoop(Beside(session), clock=clock).backfill_conversions() == 0  # type: ignore[arg-type]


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


async def test_switched_off_what_waits_stays_waiting(
    wiki: Wiki, session: AsyncSession, clock: SettableClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    pdf = (await _uploads(wiki, {"bericht.pdf": PDF}))["bericht.pdf"]
    monkeypatch.setattr(get_settings(), "convert_docling", False)
    await DueLoop(Beside(session), clock=clock).backfill_conversions()  # type: ignore[arg-type]
    r = await wiki.editor.get(f"/api/attachments/{pdf['id']}/markdown")
    assert r.status_code == 200, r.text
    assert (r.json()["state"], r.json()["error_code"]) == ("queued", None)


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


async def test_a_waiting_docling_file_says_that_the_conversion_is_off(
    wiki: Wiki, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review M5 MB5-2: nobody takes it, so it must not look as if it were being done."""
    monkeypatch.setattr(get_settings(), "convert_docling", True)
    made = await _uploads(wiki, {"bericht.pdf": PDF, "lies.txt": b"Hallo\n"})

    async def shown() -> dict[str, tuple[str, bool]]:
        listed = await wiki.editor.get(f"/api/pages/{made['bericht.pdf']['page_id']}/attachments")
        return {
            item["filename"]: (item["conversion"]["state"], item["conversion"]["switched_off"])
            for item in listed.json()["items"]
        }

    assert await shown() == {"bericht.pdf": ("queued", False), "lies.txt": ("queued", False)}
    monkeypatch.setattr(get_settings(), "convert_docling", False)
    assert await shown() == {"bericht.pdf": ("queued", True), "lies.txt": ("queued", False)}
    row = await session.get(AttachmentConversion, uuid.UUID(made["bericht.pdf"]["id"]))
    assert row is not None
    row.state, row.markdown = ConversionState.DONE, "Text"
    await session.flush()
    assert (await shown())["bericht.pdf"] == ("done", False)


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
