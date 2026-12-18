"""The private path of converting attachments (plan M5 rest, U1, task 3): a file's name
and text reach its conversion row (the text) and nothing else. After the upload, a
conversion, a failure, an unexpected error (review M5 RA3-1) and the backfill, neither shows in a log
line, an outbox payload, a metric's labels or an audit entry (the upload's own
`attachment.uploaded` audit names the file, as for every attachment)."""

import asyncio
import json
import logging
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.metrics import REGISTRY
from app.core.models_base import utcnow
from app.core.outbox import EventOutbox
from app.modules.audit.models import AuditLog
from app.modules.conversion.bounded import TooCostly
from app.modules.conversion.registry import Markdown
from app.modules.wiki.conversion_models import AttachmentConversion, ConversionState
from app.worker import conversion
from app.worker.conversion import ConversionLoop
from app.worker.due import DueLoop
from tests.factories_conversion import conversion_of, uploaded
from tests.factories_mail_loop import Beside
from tests.factories_wiki import Wiki, new_page
from tests.support.clock import SettableClock

NAME = "Kuendigungsliste Quartal.txt"
WORDS = ("Kuendigungsliste", "Abfindungsgeheimnis", "Wolkenkuckucksheim")
TEXT = "Abfindungsgeheimnis fuer Wolkenkuckucksheim\n"


@pytest.fixture(autouse=True)
def one_at_a_time(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(conversion, "AT_ONCE", 1)


def _loop(session: AsyncSession, clock: SettableClock) -> ConversionLoop:
    return ConversionLoop(Beside(session), clock=clock, paused=lambda: False)  # type: ignore[arg-type]


def _metric_labels() -> list[str]:
    return [
        json.dumps(sample.labels)
        for family in REGISTRY.collect()
        for sample in family.samples
        if sample.name.startswith("herd_")
    ]


async def test_a_files_name_and_text_reach_its_row_and_nothing_else(
    wiki: Wiki,
    session: AsyncSession,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level(logging.DEBUG)
    clock = SettableClock(utcnow() + timedelta(hours=1))  # the uploads below are due to it
    page = await new_page(wiki.editor, wiki.space_id, "Personal")
    done = await uploaded(wiki.editor, page, NAME, TEXT.encode())
    costly = await uploaded(wiki.editor, page, f"2 {NAME}", TEXT.encode())
    raising = await uploaded(wiki.editor, page, f"3 {NAME}", TEXT.encode())

    # Converted in the child: the text reaches the row.
    await _loop(session, clock).round()
    row = await conversion_of(session, done["id"])
    assert row is not None and row.state == ConversionState.DONE
    assert row.markdown is not None and WORDS[1] in row.markdown

    # A child that fails, and one whose error names the file: codes and classes only.
    async def too_costly(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        raise TooCostly(TEXT)

    monkeypatch.setattr(conversion, "convert_bounded", too_costly)
    await _loop(session, clock).round()
    failed = await conversion_of(session, costly["id"])
    assert failed is not None and failed.error_code == "conversion.too_costly"

    async def broken(path: Path, mime: str, *, cpu_seconds: int) -> Markdown:
        raise RuntimeError(f"{NAME}: {TEXT}")

    monkeypatch.setattr(conversion, "convert_bounded", broken)
    stop = asyncio.Event()
    loop = _loop(session, clock)
    real_round = loop.round

    async def once() -> bool:
        try:
            return await real_round()
        finally:
            stop.set()

    monkeypatch.setattr(loop, "round", once)
    await loop.serve(stop)
    assert "conversion.unexpected" in {r.getMessage() for r in caplog.records}
    counted = await conversion_of(session, raising["id"])
    assert counted is not None and counted.attempts == 1

    # The backfill of a file without a row.
    await session.execute(
        delete(AttachmentConversion).where(AttachmentConversion.attachment_id == raising["id"])
    )
    assert await DueLoop(Beside(session), clock=clock).backfill_conversions() == 1  # type: ignore[arg-type]

    texts = [json.dumps(e.payload) for e in await session.scalars(select(EventOutbox))]
    audits = list(await session.scalars(select(AuditLog)))
    uploads = [json.dumps(a.details) for a in audits if a.action == "attachment.uploaded"]
    assert any(WORDS[0] in t for t in uploads)  # the search would see a word
    texts += [json.dumps(a.details) for a in audits if a.action != "attachment.uploaded"]
    texts += [str(r.__dict__) for r in caplog.records]
    texts += _metric_labels()
    assert not any(word in t for t in texts for word in WORDS)
