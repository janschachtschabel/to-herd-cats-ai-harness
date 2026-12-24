"""The fix wave of M5 rest Task 1 (review RA1-1 … RA1-8): the transport refuses anything
but what `dump` writes and text the database cannot store, a type only the parent's
register knows never reaches the child, wall time and address space end a child, a
failing spawn is `TooCostly`, and a CSV file's delimiter is found."""

import json
import logging
import os
import random
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from app.modules.conversion import bounded, registry, tables, texts, transport
from app.modules.conversion.registry import Markdown


def _file(tmp_path: Path, data: bytes) -> Path:
    path = tmp_path / "datei"
    path.write_bytes(data)
    return path


@pytest.mark.parametrize(
    "answer",
    [
        b'["text",false]',
        b' {"text":"a","truncated":false}',
        b'{"truncated":false,"text":"a"}',
        b'{"text":' + b"[" * 200_000,
        b'{"text":"a\\u0000b","truncated":false}',
        b'{"text":"a\\ud800b","truncated":false}',
        b'{"text":"a\\udc00","truncated":false}',
    ],
)
def test_the_transport_refuses_another_start_deep_nesting_nul_and_lone_surrogates(
    answer: bytes,
) -> None:
    with pytest.raises(transport.TransportError):
        transport.load(answer, max_chars=10)


def test_the_transport_takes_a_pair_of_surrogates_written_as_escapes() -> None:
    assert transport.load(b'{"text":"\\ud83d\\ude00","truncated":false}', max_chars=10) == (
        Markdown("\U0001f600", False)
    )


@pytest.mark.parametrize("how", ["nul", "surrogate"])
async def test_a_child_answering_text_the_database_cannot_store_is_too_costly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, how: str
) -> None:
    monkeypatch.setattr(bounded, "CHILD", "tests.support.review_conversion_children")
    with pytest.raises(bounded.TooCostly):
        await bounded.convert_bounded(_file(tmp_path, how.encode()), "text/plain", cpu_seconds=5)


async def test_a_type_only_the_parents_register_holds_never_reaches_a_child(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.modules.drive import takeover  # noqa: PLC0415  (registers Google's types)

    started: list[object] = []

    async def spawn(*args: object, **kwargs: object) -> None:
        started.append(args)
        raise AssertionError("a child started")

    monkeypatch.setattr(bounded.asyncio, "create_subprocess_exec", spawn)
    for mime in (takeover.DOC, takeover.SHEET, takeover.SLIDES):
        assert mime in registry.CONVERTERS
        with pytest.raises(ValueError):
            await bounded.convert_bounded(_file(tmp_path, b"x"), mime, cpu_seconds=5)
    assert started == []


def test_the_child_converts_exactly_the_built_in_types() -> None:
    assert registry.IN_A_CHILD == frozenset(
        {"text/plain", "text/markdown", "text/x-markdown", "text/csv", "text/html"}
    )
    with pytest.raises(ValueError):
        registry.register("text/plain", registry.CONVERTERS["text/html"])


async def test_a_child_past_its_wall_time_is_killed_and_too_costly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(bounded, "CHILD", "tests.support.conversion_children")
    monkeypatch.setattr(bounded, "WALL_FACTOR", 0.3)  # 0.3 s for one second of CPU
    with caplog.at_level(logging.WARNING, logger=bounded.__name__):
        with pytest.raises(bounded.TooCostly):
            await bounded.convert_bounded(_file(tmp_path, b"hang"), "text/plain", cpu_seconds=1)
    [record] = [r for r in caplog.records if r.getMessage() == "conversion.child_failed"]
    assert record.returncode == -signal.SIGKILL


async def test_a_child_beyond_its_address_space_is_too_costly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(bounded, "CHILD", "tests.support.conversion_children")
    with caplog.at_level(logging.WARNING, logger=bounded.__name__):
        with pytest.raises(bounded.TooCostly):
            await bounded.convert_bounded(_file(tmp_path, b"allocate"), "text/plain", cpu_seconds=5)
    [record] = [r for r in caplog.records if r.getMessage() == "conversion.child_failed"]
    assert record.returncode == 1  # MemoryError, not a signal


@pytest.mark.parametrize("executable", ["kein-python", "nicht-ausfuehrbar"])
async def test_a_child_that_cannot_start_is_too_costly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, executable: str
) -> None:
    (tmp_path / "nicht-ausfuehrbar").write_text("")
    monkeypatch.setattr(sys, "executable", str(tmp_path / executable))
    with pytest.raises(bounded.TooCostly):
        await bounded.convert_bounded(_file(tmp_path, b"Text"), "text/plain", cpu_seconds=5)
    monkeypatch.undo()  # the slot was given back: the next conversion runs
    found = await bounded.convert_bounded(_file(tmp_path, b"Text"), "text/plain", cpu_seconds=5)
    assert found.text == "Text"


def test_the_childs_interpreter_loads_no_database_settings_or_drive(tmp_path: Path) -> None:
    page = tmp_path / "seite.html"
    page.write_bytes(b"<h1>Titel</h1><p>Text</p><table><tr><td>a</td></tr></table>")
    table = tmp_path / "tabelle.csv"
    table.write_bytes(b"a;b\n1;2\n")
    script = (
        "import json, sys\n"
        "from app.modules.conversion import child\n"
        f"child.convert(1000, 'text/html', {str(page)!r})\n"
        f"child.convert(1000, 'text/csv', {str(table)!r})\n"
        "print(json.dumps(sorted(sys.modules)))\n"
    )
    done = subprocess.run(
        [sys.executable, "-E", "-s", "-c", script],
        cwd=bounded.ROOT,
        env={"PATH": os.environ.get("PATH", os.defpath), "LC_ALL": "C.UTF-8"},
        capture_output=True,
        check=True,
        timeout=60,
    )
    loaded = json.loads(done.stdout)
    assert "app.modules.conversion.child" in loaded
    refused = ("sqlalchemy", "pydantic", "app.core.db", "app.core.config", "app.modules.drive")
    assert [m for m in loaded if m.startswith(refused) or m.startswith("app.modules.wiki")] == []


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ("Name;Preis\nÄpfel;3,50\n", "| Name | Preis |\n| --- | --- |\n| Äpfel | 3,50 |"),
        ("Name\tPreis\nÄpfel\t3,50\n", "| Name | Preis |\n| --- | --- |\n| Äpfel | 3,50 |"),
        ("Name,Menge\nÄpfel,3\n", "| Name | Menge |\n| --- | --- |\n| Äpfel | 3 |"),
        ('"a;b",c\n1,2\n', "| a;b | c |\n| --- | --- |\n| 1 | 2 |"),
        ('"Notiz\n1,2";x;y\n1;2;3\n', "| Notiz 1,2 | x | y |\n| --- | --- | --- |\n| 1 | 2 | 3 |"),
        ("Name\nÄpfel\n", "| Name |\n| --- |\n| Äpfel |"),
    ],
)
def test_a_csv_files_delimiter_is_found_in_its_first_line(data: str, expected: str) -> None:
    assert tables.from_csv(data.encode()) == Markdown(expected, False)


def test_a_sheet_from_google_is_always_comma_separated() -> None:
    from app.modules.drive import takeover  # noqa: PLC0415

    found = registry.CONVERTERS[takeover.SHEET](b"Name;Preis\nApfel;3\n")
    assert found == Markdown("| Name;Preis |\n| --- |\n| Apfel;3 |", False)


def test_the_delimiter_search_reads_a_bounded_start() -> None:
    data = ('"' + "x" * (tables.SCAN_CHARS * 2) + '"' + ";a\n").encode()
    assert tables.delimiter_of(data.decode()) == ","


def test_a_cell_cut_at_its_limit_marks_the_table_truncated() -> None:
    long = "x" * (tables.MAX_CELL_CHARS + 1)
    found = tables.from_csv(f"a,b\n{long},1\n".encode())
    assert found.truncated
    assert f"| {'x' * tables.MAX_CELL_CHARS} | 1 |" in found.text
    spaced = "x" * tables.MAX_CELL_CHARS + " " * 50 + "y"
    assert tables.from_csv(f"a\n{spaced}\n".encode()).truncated
    exact = "x" * tables.MAX_CELL_CHARS + "   "
    assert not tables.from_csv(f"a\n{exact}\n".encode()).truncated


def _from_text_whole(data: bytes) -> Markdown:
    """`texts.from_text` as written before it stopped early: every paragraph written."""
    import re  # noqa: PLC0415

    from app.core.markdown_escape import clean  # noqa: PLC0415

    text = clean(texts.decoded(data).replace("\r\n", "\n").replace("\r", "\n"))
    paragraphs = [p for p in re.split(r"\n[ \t]*\n", text) if p.strip()]
    written = "\n\n".join(
        "\\\n".join(texts._plain_line(line) for line in p.strip("\n").split("\n"))
        for p in paragraphs
    )
    return texts.cut(written)


def _samples() -> list[bytes]:
    rng = random.Random(5)
    pieces = ["Wort", " ", "\n", "\n\n", "\n \t\n", "- ", "1. ", "|", "*", "\r\n", "\x00", "ä"]
    found = [b"", b"\n\n\n", b"x" * texts.MAX_CHARS, b"x" * (texts.MAX_CHARS + 1)]
    found += [("a\n\n" * (texts.MAX_CHARS // 3 + k)).encode() for k in (-2, -1, 0, 1, 2)]
    found += [("- b\n" * (texts.MAX_CHARS // 5 + k)).encode() for k in (-1, 0, 1, 50)]
    for size in (10, 1000, 60_000, 120_000, 300_000):
        found.append("".join(rng.choice(pieces) for _ in range(size)).encode())
    return found


def test_plain_text_stopping_early_writes_what_writing_it_whole_writes() -> None:
    for data in _samples():
        assert texts.from_text(data) == _from_text_whole(data)
