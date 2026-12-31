"""Hostile PDF and Office files (spec 2026-12-30): read in the real child under its real
address space (`bounded.DOCUMENT_MEMORY_BYTES`) and a short CPU time, each ends as text of
at most a page's length or as one of the outcomes the worker knows, never otherwise."""

import resource
from pathlib import Path

import pytest

from app.modules.conversion import bounded, office_limits, texts
from tests.support.document_hostile import SHAPES

SIZE = 12 * 1024 * 1024  # unpacked; 190 MiB of each were tried by hand (spec, Measured)
CPU_SECONDS = 4
# What always ends without text: broken on purpose.
BROKEN = ("docx_unclosed", "pdf_no_table", "pdf_one_page_often", "pdf_pages_in_a_circle")
# One single word, attribute or drawing order as large as the file: read or given up,
# as the machine is quick enough.
EITHER = ("docx_attributes", "pdf_one_text")


@pytest.mark.parametrize("shape", sorted(SHAPES))
async def test_a_hostile_document_ends_within_its_limits(shape: str, tmp_path: Path) -> None:
    mime, build = SHAPES[shape]
    path = tmp_path / "file"
    path.write_bytes(build(SIZE))
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        found = await bounded.convert_bounded(path, mime, cpu_seconds=CPU_SECONDS)
    except bounded.TooCostly:
        assert shape in BROKEN + EITHER
    else:
        assert shape not in BROKEN
        assert len(found.text) <= texts.MAX_CHARS
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    spent = after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
    assert spent < CPU_SECONDS + 1.5


async def test_an_office_file_that_states_too_much_is_not_unpacked(tmp_path: Path) -> None:
    mime, build = SHAPES["docx_empty_paragraphs"]
    path = tmp_path / "file"
    path.write_bytes(build(office_limits.MAX_UNPACKED_BYTES))
    with pytest.raises(office_limits.TooLarge):
        await bounded.convert_bounded(path, mime, cpu_seconds=CPU_SECONDS)
