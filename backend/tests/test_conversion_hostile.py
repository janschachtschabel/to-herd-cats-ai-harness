"""Hostile files at the conversion limit (plan M5 rest, Review Focus 2): converting never
raises and never does more work than a fixed count of Python calls, and keeps at most a
page's length. Work is counted as calls (`sys.setprofile`), never timed, as
`test_ical_hostile.py` does; what the count misses (work inside C calls) the child's
CPU limit bounds (`test_conversion_bounded.py`).

`HERD_TEST_CONVERT_WALL=1` also times each shape (a loose check, off by default)."""

import os
import sys
import time
from types import FrameType

import pytest

from app.modules.conversion import texts
from app.modules.conversion.registry import CONVERTERS, Markdown
from tests.support.conversion_hostile import SHAPES, SIZE

MAX_CALLS = 15_000_000
MAX_SECONDS = 15  # loosely: at most about 5 s each on a developer machine


def _counted(mime: str, data: bytes) -> tuple[Markdown, int]:
    count = 0

    def note(frame: FrameType, event: str, arg: object) -> None:
        nonlocal count
        if event == "call":
            count += 1

    sys.setprofile(note)
    try:
        found = CONVERTERS[mime](data)
    finally:
        sys.setprofile(None)
    return found, count


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_a_hostile_file_at_the_size_limit_converts_within_a_fixed_count_of_calls(
    shape: str,
) -> None:
    mime, build = SHAPES[shape]
    data = build(SIZE)
    assert SIZE * 0.9 <= len(data) <= SIZE * 1.1
    found, calls = _counted(mime, data)
    assert calls < MAX_CALLS, calls
    assert len(found.text) <= texts.MAX_CHARS
    assert "\x00" not in found.text


@pytest.mark.skipif(not os.environ.get("HERD_TEST_CONVERT_WALL"), reason="timed: on request only")
@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_a_hostile_file_at_the_size_limit_converts_in_seconds(shape: str) -> None:
    mime, build = SHAPES[shape]
    data = build(SIZE)
    began = time.process_time()
    CONVERTERS[mime](data)
    assert time.process_time() - began < MAX_SECONDS
