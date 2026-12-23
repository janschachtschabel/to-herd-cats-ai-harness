"""An Office file is judged by its archive's directory before anything is unpacked
(plan M5 rest, decision 13, task 8): at most 5,000 entries and 200 MiB unpacked in
all, as the directory states them; nothing of an entry is read."""

import io
import struct
import subprocess
import sys
import zipfile

import pytest

from app.modules.conversion import bounded, office_limits


def _zip(entries: int, size: int = 0) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as made:
        for n in range(entries):
            made.writestr(f"word/{n}.xml", b"\0" * size)
    return buffer.getvalue()


def _stating(data: bytes, size: int) -> bytes:
    """The archive with every record of its directory stating `size` unpacked bytes."""
    changed, at = bytearray(data), data.find(b"PK\x01\x02")
    while at >= 0:
        changed[at + 24 : at + 28] = struct.pack("<L", size)
        at = data.find(b"PK\x01\x02", at + 4)
    return bytes(changed)


def test_an_ordinary_archive_passes_and_is_left_at_its_start() -> None:
    file = io.BytesIO(_zip(3, 100))
    file.seek(7)
    office_limits.check(file)
    assert file.tell() == 0


def test_the_bounds_are_inclusive() -> None:
    office_limits.check(io.BytesIO(_zip(office_limits.MAX_ENTRIES)))
    half = office_limits.MAX_UNPACKED_BYTES // 2
    office_limits.check(io.BytesIO(_stating(_zip(2), half)))


@pytest.mark.parametrize(
    "data",
    [
        _zip(office_limits.MAX_ENTRIES + 1),
        _stating(_zip(2), office_limits.MAX_UNPACKED_BYTES // 2 + 1),
        _zip(1, office_limits.MAX_UNPACKED_BYTES + 1),
    ],
    ids=["entries", "sum", "bomb"],
)
def test_beyond_a_bound_is_too_large(data: bytes) -> None:
    with pytest.raises(office_limits.TooLarge):
        office_limits.check(io.BytesIO(data))


def test_a_directory_of_long_names_is_too_large_before_it_is_walked() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as made:
        for n in range(200):
            made.writestr(f"{n:05}" + "x" * 60_000, b"")
    with pytest.raises(office_limits.TooLarge):
        office_limits.check(io.BytesIO(buffer.getvalue()))


@pytest.mark.parametrize("data", [b"", b"%PDF-1.7", _zip(3)[:-30], b"PK\x05\x06" + b"\xff" * 18])
def test_what_is_no_archive_is_unreadable(data: bytes) -> None:
    with pytest.raises(office_limits.Unreadable):
        office_limits.check(io.BytesIO(data))


def test_a_directory_that_understates_its_records_is_unreadable() -> None:
    data = bytearray(_zip(3))
    end = data.rfind(b"PK\x05\x06")
    data[end + 8 : end + 12] = struct.pack("<HH", 1, 1)
    with pytest.raises(office_limits.Unreadable):
        office_limits.check(io.BytesIO(bytes(data)))


def test_an_entrys_bytes_are_never_looked_at() -> None:
    """A damaged entry passes: only the directory is judged."""
    data = bytearray(_zip(1, 4096))
    start = data.find(b"PK\x01\x02")
    data[:start] = b"\xff" * start
    office_limits.check(io.BytesIO(bytes(data)))


def test_the_check_loads_no_settings_and_no_database() -> None:
    script = (
        "import sys\nimport app.modules.conversion.office_limits\n"
        "print([m for m in sys.modules if m.startswith(('sqlalchemy', 'fastapi', 'app.modules.wiki'))])"
    )
    done = subprocess.run(
        [sys.executable, "-E", "-s", "-c", script],
        cwd=bounded._ROOT,
        capture_output=True,
        check=True,
    )
    assert done.stdout.strip() == b"[]"
