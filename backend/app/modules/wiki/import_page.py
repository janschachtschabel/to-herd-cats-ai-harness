"""One Markdown file of an import, read from the archive (`transfer.py`): its front
matter and text, or why it is skipped, and in both cases whether it locks its page for AI.
The lock of a file that is skipped still holds for what arrives at its page's path: the
page made empty for the pages below it, and its attachments, whose lock may be the
page's alone (audit AU8). A file that cannot be read at all locks, in doubt.
"""

import asyncio
import zipfile
from dataclasses import dataclass, field

from app.modules.wiki import archive, frontmatter
from app.modules.wiki.import_layout import LED, locked, strings
from app.modules.wiki.models import MAX_CONTENT_CHARS, MAX_PROPERTIES_CHARS
from app.modules.wiki.vault import notes


@dataclass(frozen=True, slots=True)
class PageFile:
    locked: bool
    refused: str | None = None  # the reason it is skipped for
    meta: frontmatter.Meta = field(default_factory=dict)
    body: str = ""
    properties: str = ""  # what the front matter holds besides, as written


async def read_page(zipped: zipfile.ZipFile, info: zipfile.ZipInfo) -> PageFile:
    try:
        raw = await asyncio.to_thread(
            archive.read_entry, zipped, info, MAX_CONTENT_CHARS * 4 + 4096
        )
    except archive.UNREADABLE:
        return PageFile(True, "unreadable")
    if raw is None:
        return PageFile(True, "too_large")
    try:
        text, valid = raw.decode("utf-8"), True
    except UnicodeDecodeError:
        text, valid = raw.decode("utf-8", "replace"), False
    meta, body = frontmatter.parse(text)
    lock = locked(meta)
    if not valid or "\x00" in text:
        return PageFile(lock, "invalid_text")
    if any("\x00" in v for value in meta.values() for v in strings(value)):
        return PageFile(lock, "invalid_text")  # a NUL written as a JSON escape
    if len(body) > MAX_CONTENT_CHARS:
        return PageFile(lock, "too_large")
    properties = notes.rest(notes.front_of(text), LED)
    if len(properties) > MAX_PROPERTIES_CHARS:
        return PageFile(lock, "too_large")
    return PageFile(lock, None, meta, body, properties)
