"""The picture we keep (`users/photo.clean`): the JPEG a decoder needs, nothing else."""

from pathlib import Path

import pytest

from app.core.errors import ValidationFailed
from app.modules.users.photo import PhotoTypeRefused, clean, tag_of

DATA = Path(__file__).parent / "data" / "people"
PORTRAIT = (DATA / "portrait.jpg").read_bytes()
PROGRESSIVE = (DATA / "progressive.jpg").read_bytes()


def _scan(data: bytes) -> bytes:
    return data[data.index(b"\xff\xda") :]


def test_metadata_go_and_the_picture_stays() -> None:
    assert b"SecretCameraMaker" in PORTRAIT
    assert b"SecretComment" in PORTRAIT
    kept = clean(PORTRAIT)
    assert b"Secret" not in kept
    assert b"Exif" not in kept
    assert _scan(kept) == _scan(PORTRAIT)
    assert clean(kept) == kept


def test_every_scan_of_a_progressive_picture_stays() -> None:
    assert PROGRESSIVE.count(b"\xff\xda") > 1
    assert clean(PROGRESSIVE) == PROGRESSIVE


def test_nothing_follows_the_pictures_end() -> None:
    assert clean(PROGRESSIVE + b"<script>alert(1)</script>") == PROGRESSIVE


def test_a_thumbnail_in_the_jfif_header_goes() -> None:
    header = b"JFIF\0\x01\x02\0\0\x01\0\x01\x01\x01" + b"abc"
    segment = b"\xff\xe0" + (len(header) + 2).to_bytes(2) + header
    assert b"abc" in (hidden := PROGRESSIVE[:2] + segment + PROGRESSIVE[20:])
    assert clean(hidden) == PROGRESSIVE[:2] + PROGRESSIVE[20:]


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"\xff\xd8",
        b"\xff\xd8\xff\xd9",
        b"\x89PNG\r\n\x1a\n" + b"\0" * 40,
        b"<svg xmlns='http://www.w3.org/2000/svg'/>",
        PORTRAIT[:-2],  # never ends
        PORTRAIT[: len(PORTRAIT) // 40],
        PORTRAIT[:2] + _scan(PORTRAIT),  # a scan without a frame
        PORTRAIT[:2] + b"\xff\xc4\xff\xff" + PORTRAIT[2:],  # a length beyond the file
        b"\xff\xd8\xff\xe0\0\x01" + PORTRAIT[2:],
        b"\xff" * 5000,
    ],
)
def test_anything_else_is_refused(data: bytes) -> None:
    with pytest.raises(PhotoTypeRefused):
        clean(data)


def test_a_large_picture_is_refused() -> None:
    with pytest.raises(ValidationFailed) as refused:
        clean((DATA / "wide.jpg").read_bytes())
    assert refused.value.code == "users.photo_too_large"


def test_the_tag_names_the_picture() -> None:
    assert tag_of(PORTRAIT) == tag_of(PORTRAIT) != tag_of(PROGRESSIVE)
    assert len(tag_of(PORTRAIT)) == 16


def test_a_file_of_endless_empty_tables_is_no_picture() -> None:
    with pytest.raises(PhotoTypeRefused):
        clean(PORTRAIT[:2] + b"\xff\xdb\x00\x02" * 1_000 + PORTRAIT[2:])
