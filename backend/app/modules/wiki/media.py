"""Recordings, films and further pictures by their magic bytes (spec 2026-12-25-obsidian): what
an Obsidian vault may hold. All of them are only ever downloaded, never shown inline."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FileType:
    mime: str
    extensions: frozenset[str]
    inline: bool = False  # raster images may be shown in the page


def _t(mime: str, *extensions: str) -> FileType:
    return FileType(mime, frozenset(extensions))


AVIF = _t("image/avif", "avif")
BMP = _t("image/bmp", "bmp")
MP3 = _t("audio/mpeg", "mp3")
M4A = _t("audio/mp4", "m4a")
OGG = _t("audio/ogg", "ogg", "oga", "opus", "ogv")
WAV = _t("audio/wav", "wav")
FLAC = _t("audio/flac", "flac")
MP4 = _t("video/mp4", "mp4", "m4v")
MOV = _t("video/quicktime", "mov")
THREE_GP = _t("video/3gpp", "3gp")
WEBM = _t("video/webm", "webm")
MKV = _t("video/x-matroska", "mkv")

_PICTURES = (b"heic", b"heix", b"hevc", b"mif1", b"msf1")  # HEIF, taken by no browser
_MP3_FRAMES = (b"\xff\xfb", b"\xff\xfa", b"\xff\xf3", b"\xff\xf2")


def detect(head: bytes, ext: str) -> FileType | None:
    """Each mark is longer than its letters, so a text that begins with them stays text."""
    if head[:1] == b"\x00" and head[4:8] == b"ftyp":  # one container for all of these
        if head[8:12] in (b"avif", b"avis"):
            return AVIF
        if head[8:12] in _PICTURES:
            return None
        return next((t for t in (M4A, MOV, THREE_GP) if ext in t.extensions), MP4)
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return MKV if ext in MKV.extensions else WEBM
    if head[:3] == b"ID3" and head[3:4] in (b"\x02", b"\x03", b"\x04"):
        return MP3
    if head[:2] in _MP3_FRAMES:
        return MP3
    if head[:4] == b"OggS" and head[4:5] == b"\x00":
        return OGG
    if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        return WAV
    if head[:4] == b"fLaC" and head[4:5] in (b"\x00", b"\x80"):
        return FLAC
    if head[:2] == b"BM" and head[6:10] == bytes(4):
        return BMP
    return None
