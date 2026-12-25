"""What an uploaded file is, decided by its content (HTML and SVG only as downloads, plan
M5 rest decision 3 and spec 2026-12-25-obsidian; recordings, films, canvases: what a
vault holds, `media.py`).

Binary formats by their magic bytes; Office files and ZIP by the archive's entries;
text when it is all valid UTF-8 without NUL. Of a text, the first `_MARKUP_WINDOW`
(1,024) bytes after one UTF-8 BOM and ASCII white space are looked at, lower-cased
(nothing is parsed whole, JSON included: it is served as a download like any text):
HTML when they begin with `<!doctype` + white space + `html`, `<html`, `<head` or
`<body`, the name ended by white space, `>` or `/`; else refused when any of the eight
`_MARKUP` markers (`<html`, `<svg`, `<script`, `<!doctype`, `<?xml`, `<body`, `<head`,
`<iframe`) appears anywhere in them (so XHTML with its `<?xml` prolog and a
document behind a comment or a fragment are refused; SVG is taken as a file named
`.svg` alone); else TXT, Markdown, CSV or JSON
by the extension. This is no content filter: markup that opens no document, or comes
after the window, is stored as text; the protection is the serving (`served_mime`:
HTML never as HTML, text with `charset=utf-8`; every download `attachment`, `nosniff`,
CSP `sandbox`), never the detection. The file name's extension must then belong to
what was found: a `bild.png` or `notiz.txt` that is HTML is a mismatch, and so is a
PNG named `seite.html` or a fragment (text) named `.html`.
"""

import re
from typing import IO

from app.core.errors import AppError
from app.modules.wiki import archive, media
from app.modules.wiki.media import FileType


class UnsupportedType(AppError):
    status_code = 415
    code = "attachment.type_not_allowed"


def _t(mime: str, *extensions: str, inline: bool = False) -> FileType:
    return FileType(mime, frozenset(extensions), inline)


PNG = _t("image/png", "png", inline=True)
JPEG = _t("image/jpeg", "jpg", "jpeg", inline=True)
GIF = _t("image/gif", "gif", inline=True)
WEBP = _t("image/webp", "webp", inline=True)
PDF = _t("application/pdf", "pdf")
ZIP = _t("application/zip", "zip")
DOCX = _t("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx")
XLSX = _t("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx")
PPTX = _t("application/vnd.openxmlformats-officedocument.presentationml.presentation", "pptx")
TEXT = _t("text/plain", "txt")
MARKDOWN = _t("text/markdown", "md", "markdown")
CSV = _t("text/csv", "csv")
JSON = _t("application/json", "json")
HTML = _t("text/html", "html", "htm")
SVG = _t("image/svg+xml", "svg")
CANVAS = _t("application/vnd.obsidian.canvas", "canvas")
BASE = _t("application/vnd.obsidian.base", "base")
TEXT_TYPES = (TEXT, MARKDOWN, CSV, JSON, CANVAS, BASE)
# What a download may name as its type; anything else goes out as bytes to save
# (HTML included: opened from the app's origin it could run).
_SERVED_AS_IS = frozenset(t.mime for t in (PNG, JPEG, GIF, WEBP, PDF, ZIP, DOCX, XLSX, PPTX, JSON))
_SERVED_AS_TEXT = frozenset(t.mime for t in (TEXT, MARKDOWN, CSV))

_ZIP_MAGIC = (b"PK\x03\x04", b"PK\x05\x06")
_OFFICE = {"word/": DOCX, "xl/": XLSX, "ppt/": PPTX}
# Markup a browser would render or run, at the start of a text file.
_MARKUP = (b"<html", b"<svg", b"<script", b"<!doctype", b"<?xml", b"<body", b"<head", b"<iframe")
_MARKUP_WINDOW = 1024
# The opening of an HTML document, its name ended (`<header>` is no `<head`).
_HTML_START = re.compile(rb"(?:<!doctype\s+html|<html|<head|<body)[\s>/]")


_PICTURES = frozenset(t.mime for t in (PNG, JPEG, GIF, WEBP))


def is_picture(mime: str) -> bool:
    """Whether a page shows the file itself."""
    return mime in _PICTURES


def extension_of(filename: str) -> str:
    _, dot, ext = filename.rpartition(".")
    return ext.lower() if dot else ""


def served_mime(mime: str) -> str:
    """The `Content-Type` a stored attachment of type `mime` is downloaded with."""
    if mime in _SERVED_AS_TEXT:
        return f"{mime}; charset=utf-8"
    if mime in _SERVED_AS_IS:
        return mime
    return "application/octet-stream"


def detect(head: bytes, is_text: bool, file: IO[bytes], filename: str) -> FileType:
    """The type of the content in `file` (seekable; `head` are its first bytes), as
    allowed for `filename`; `UnsupportedType` (415) otherwise."""
    if head[:4] in _ZIP_MAGIC:  # an archive, or nothing allowed (never text)
        found = _archive(file)
    else:
        found = _binary(head, extension_of(filename)) or (
            _text(head, filename) if is_text else None
        )
    if found is None:
        raise UnsupportedType()
    if extension_of(filename) not in found.extensions:
        raise UnsupportedType(code="attachment.type_mismatch")
    return found


def _binary(head: bytes, ext: str) -> FileType | None:
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return PNG
    if head.startswith(b"\xff\xd8\xff"):
        return JPEG
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return GIF
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return WEBP
    if head.startswith(b"%PDF-"):
        return PDF
    return media.detect(head, ext)


def _archive(file: IO[bytes]) -> FileType | None:
    """ZIP, or the Office format whose parts it holds (names only, read one directory
    record at a time; nothing is unpacked). A broken archive is nothing allowed."""
    office: set[FileType] = set()
    typed = False
    try:
        found = archive.directory(file)
        for raw in archive.entry_names(file, found, limit=None):
            name = raw.decode("utf-8", "replace")
            typed = typed or name == "[Content_Types].xml"
            office.update(kind for prefix, kind in _OFFICE.items() if name.startswith(prefix))
    except (AppError, OSError, ValueError):
        return None
    if typed:
        for kind in _OFFICE.values():  # the first that fits, as before
            if kind in office:
                return kind
    return ZIP


def _text(head: bytes, filename: str) -> FileType | None:
    start = head.removeprefix(b"\xef\xbb\xbf").lstrip()[:_MARKUP_WINDOW].lower()
    if _HTML_START.match(start):
        return HTML
    ext = extension_of(filename)
    if ext == "svg" and b"<svg" in head.lower():
        return SVG
    if any(marker in start for marker in _MARKUP):
        return None
    return next((t for t in TEXT_TYPES if ext in t.extensions), TEXT)
