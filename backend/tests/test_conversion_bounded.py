"""A conversion under limits (plan M5 rest, decision 7): the register's converter runs in
a child process with a CPU-time and an address-space limit, an environment without the
process's settings and a bounded JSON answer; whatever goes wrong there is `TooCostly`,
and at most `SLOTS` children run per event loop (`Busy` beyond the queue)."""

import asyncio
import json
import logging
import signal
from pathlib import Path
from weakref import WeakKeyDictionary

import pytest

from app.modules.conversion import bounded, office_limits, transport
from app.modules.conversion.registry import CONVERTERS, Markdown
from tests.support import documents

SAMPLES = {
    "text/plain": b"Erste Zeile\n- kein Punkt\n\nZweiter Absatz",
    "text/markdown": b"# Titel\n\n*fett* und [Link](https://example.org)\n",
    "text/csv": "Name,Menge\nÄpfel,3\nBirnen,4\n".encode(),
    "text/html": b"<html><body><h1>Titel</h1><p>Text &amp; mehr<script>x</script></p>",
}


def _file(tmp_path: Path, data: bytes) -> Path:
    path = tmp_path / "datei"
    path.write_bytes(data)
    return path


@pytest.mark.parametrize("mime", sorted(SAMPLES))
async def test_each_kind_converts_as_the_converter_does_in_process(
    tmp_path: Path, mime: str
) -> None:
    found = await bounded.convert_bounded(_file(tmp_path, SAMPLES[mime]), mime, cpu_seconds=20)
    assert found == CONVERTERS[mime](SAMPLES[mime])
    assert found.text


async def test_a_shorter_limit_cuts_the_text(tmp_path: Path) -> None:
    data = b"wort " * 1000
    found = await bounded.convert_bounded(
        _file(tmp_path, data), "text/plain", cpu_seconds=20, max_chars=100
    )
    assert found.truncated and len(found.text) <= 100


async def test_a_type_without_a_converter_is_refused_before_a_child_starts(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError):
        await bounded.convert_bounded(_file(tmp_path, b"x"), "image/png", cpu_seconds=20)


async def test_a_child_beyond_its_cpu_time_is_too_costly(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A stand-in that burns CPU under the real child's limits: no shape whose cost
    # depends on how fast the runner is (CI's were too fast for one second).
    monkeypatch.setattr(bounded, "CHILD", "tests.support.conversion_children")
    path = _file(tmp_path, b"burn")
    with caplog.at_level(logging.WARNING, logger=bounded.__name__):
        with pytest.raises(bounded.TooCostly):
            await bounded.convert_bounded(path, "text/plain", cpu_seconds=1)
    [record] = [r for r in caplog.records if r.getMessage() == "conversion.child_failed"]
    assert record.returncode == -signal.SIGXCPU  # the CPU limit, not the wall time


async def test_the_child_sees_no_setting(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HERD_SECRET_KEY", "geheim")
    monkeypatch.setattr(bounded, "CHILD", "tests.support.conversion_children")
    path = _file(tmp_path, b"environment")
    found = await bounded.convert_bounded(path, "text/plain", cpu_seconds=5)
    assert json.loads(found.text) == ["LC_ALL", "PATH"]


@pytest.mark.parametrize("how", ["flood", "garbage", "exit"])
async def test_an_answer_beyond_the_limit_or_out_of_shape_is_too_costly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, how: str
) -> None:
    monkeypatch.setattr(bounded, "CHILD", "tests.support.conversion_children")
    path = _file(tmp_path, how.encode())
    with pytest.raises(bounded.TooCostly):
        await bounded.convert_bounded(path, "text/plain", cpu_seconds=5)


async def test_beyond_the_slots_and_the_queue_a_caller_is_busy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bounded, "CHILD", "tests.support.conversion_children")
    monkeypatch.setattr(bounded, "SLOTS", 1)
    monkeypatch.setattr(bounded, "QUEUE", 0)
    monkeypatch.setattr(bounded, "_GATES", WeakKeyDictionary())  # a gate of these sizes
    path = _file(tmp_path, b"sleep")
    first = asyncio.create_task(bounded.convert_bounded(path, "text/plain", cpu_seconds=5))
    await asyncio.sleep(0.2)
    with pytest.raises(bounded.Busy):
        await bounded.convert_bounded(path, "text/plain", cpu_seconds=5)
    assert (await first).text == "wach"


def test_the_transport_takes_back_only_what_it_writes() -> None:
    written = transport.dump(Markdown("Text", True))
    assert transport.load(written, max_chars=10) == Markdown("Text", True)
    for answer in (
        b'{"text":"Text","truncated":true,"mehr":1}',
        b'{"text":"Text"}',
        b'{"text":1,"truncated":false}',
        b'{"text":"Text","truncated":"ja"}',
        b'["Text",false]',
        b"\xff",
        transport.dump(Markdown("x" * 11, False)),
    ):
        with pytest.raises(transport.TransportError):
            transport.load(answer, max_chars=10)


async def test_a_document_is_read_in_the_child_and_says_why_it_was_not(tmp_path: Path) -> None:
    async def read(data: bytes, kind: str) -> str:
        found = await bounded.convert_bounded(_file(tmp_path, data), kind, cpu_seconds=20)
        return found.text

    pdf = "application/pdf"
    word = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    assert await read(documents.pdf([["Grüße"]]), pdf) == "Grüße"
    assert await read(documents.docx(documents.para("Grüße")), word) == "Grüße"
    with pytest.raises(bounded.PasswordNeeded):
        await read(documents.protected_pdf("sesam"), pdf)
    parts = {f"word/{n}.xml": "" for n in range(office_limits.MAX_ENTRIES)}
    with pytest.raises(office_limits.TooLarge):
        await read(documents.package("word/document.xml", parts), word)
    with pytest.raises(bounded.TooCostly):
        await read(b"%PDF-1.7 nichts", pdf)
