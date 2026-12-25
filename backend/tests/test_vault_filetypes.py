"""What a vault may hold besides notes and pictures (spec 2026-12-25-obsidian): recordings,
films, drawings, canvases. Found by their content, only ever served as bytes to save."""

import io

import pytest

from app.modules.wiki import filetypes

SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><path/></svg>'


def _detect(data: bytes, name: str) -> str:
    try:
        text = b"\x00" not in data and bool(data.decode())
    except UnicodeDecodeError:
        text = False
    return filetypes.detect(data[:4096], text, io.BytesIO(data), name).mime


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("a.svg", SVG),
        ("a.svg", b'<?xml version="1.0"?>\n<!-- drawn -->\n' + SVG),
        ("Tafel.canvas", b'{"nodes": []}'),
        ("Liste.base", b"views:\n  - type: table\n"),
        ("a.mp3", b"ID3\x04\x00\x00" + bytes(20)),
        ("a.mp3", b"\xff\xfb\x90\x00" + bytes(20)),
        ("a.m4a", b"\x00\x00\x00\x20ftypM4A " + bytes(20)),
        ("a.mp4", b"\x00\x00\x00\x20ftypisom" + bytes(20)),
        ("a.mov", b"\x00\x00\x00\x14ftypqt  " + bytes(20)),
        ("a.3gp", b"\x00\x00\x00\x14ftyp3gp5" + bytes(20)),
        ("a.avif", b"\x00\x00\x00\x20ftypavif" + bytes(20)),
        ("a.ogg", b"OggS\x00\x02" + bytes(20)),
        ("a.wav", b"RIFF\x24\x00\x00\x00WAVEfmt " + bytes(20)),
        ("a.flac", b"fLaC\x00\x00\x00\x22" + bytes(20)),
        ("a.webm", b"\x1a\x45\xdf\xa3" + bytes(20)),
        ("a.mkv", b"\x1a\x45\xdf\xa3" + bytes(20)),
        ("a.bmp", b"BM\x46\x00\x00\x00\x00\x00\x00\x00\x36\x00" + bytes(20)),
    ],
)
def test_a_vaults_files_are_taken_and_served_as_bytes(name: str, data: bytes) -> None:
    assert filetypes.served_mime(_detect(data, name)) == "application/octet-stream"


@pytest.mark.parametrize(
    ("name", "data", "code"),
    [
        ("a.png", SVG, "type_not_allowed"),
        ("a.txt", SVG, "type_not_allowed"),
        ("a.svg", b"<html><svg/></html>", "type_mismatch"),
        ("a.svg", b"<script>alert(1)</script>", "type_not_allowed"),
        ("a.svg", b"kein Bild", "type_mismatch"),
        ("a.mp4", b"\x00\x00\x00\x20ftypheic" + bytes(20), "type_not_allowed"),
        ("a.mp3", b"\x00\x00\x00\x20ftypisom" + bytes(20), "type_mismatch"),
        ("a.canvas", b"\x00\x01", "type_not_allowed"),
    ],
)
def test_what_a_name_only_claims_is_refused(name: str, data: bytes, code: str) -> None:
    with pytest.raises(filetypes.UnsupportedType) as refused:
        _detect(data, name)
    assert refused.value.code == f"attachment.{code}"


@pytest.mark.parametrize("text", [b"BMW, Audi", b"ID3-Tags lesen", b"fLaC und OggS", b"OggS?"])
def test_a_text_that_begins_like_a_file_stays_a_text(text: bytes) -> None:
    assert _detect(text, "a.txt") == "text/plain"
