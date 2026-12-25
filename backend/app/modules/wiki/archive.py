"""Reading an uploaded ZIP without trusting it.

- Directory: nothing the archive declares about itself is trusted. The central
  directory is located from the end record and walked record by record with bounded
  memory (`core/zip_directory.py`, `entry_names`); the walk stops at the entry limit,
  and a directory whose records disagree with the declared count or size is no ZIP.
  Only then does `zipfile` parse it, and only up to `MAX_DIRECTORY_BYTES`.
- zip64: an import is at most 100 MiB, so no archive needs it. One that has a zip64
  locator (which `zipfile` would follow to a directory of its own) or an end record
  asking for zip64 is refused before `zipfile` sees it (review M2 S4).
- Size: the sum of the declared sizes is checked up front; reads are bounded too, and
  `zipfile` never yields more than an entry declares (a lie fails its CRC check).
- Names: no absolute paths, drive letters, `..`, symlinks or other special files; the
  caller gets clean segments or a reason to skip the entry.
"""

import stat
import zipfile
import zlib
from collections.abc import Iterator
from typing import IO

from app.core import zip_directory
from app.core.errors import AppError, ValidationFailed
from app.core.zip_directory import Directory

MAX_ENTRIES = 2000
MAX_UNPACKED_BYTES = 200 * 1024 * 1024
# What 2,000 ordinary records take with room to spare (about 150 bytes each in practice).
MAX_DIRECTORY_BYTES = MAX_ENTRIES * 2048


class ArchiveTooLarge(AppError):
    status_code = 413
    code = "import.too_large"


def invalid_zip() -> ValidationFailed:
    return ValidationFailed(code="import.invalid_zip")


def directory(file: IO[bytes]) -> Directory:
    """The central directory as the last end record states it; `invalid_zip` when there
    is none, it points outside the file, or the archive uses zip64."""
    try:
        return zip_directory.directory(file)
    except zip_directory.NotAZip:
        raise invalid_zip() from None


def entry_names(file: IO[bytes], found: Directory, limit: int | None) -> Iterator[bytes]:
    """The raw name of each record of the central directory (`zip_directory.records`).
    More than `limit` records is `ArchiveTooLarge`; a directory that contradicts itself
    is `invalid_zip`."""
    try:
        for record in zip_directory.records(file, found, limit):
            yield record.name
    except zip_directory.TooManyEntries:
        raise ArchiveTooLarge() from None
    except zip_directory.NotAZip:
        raise invalid_zip() from None


def open_archive(file: IO[bytes]) -> zipfile.ZipFile:
    """The archive, once its directory and declared sizes are within the limits; 413
    `import.too_large` above them, 422 `import.invalid_zip` if it is no ZIP."""
    found = directory(file)
    if found.entries > MAX_ENTRIES or found.size > MAX_DIRECTORY_BYTES:
        raise ArchiveTooLarge()
    for _ in entry_names(file, found, MAX_ENTRIES):
        pass
    try:
        file.seek(0)
        archive = zipfile.ZipFile(file)
    except (zipfile.BadZipFile, OSError, ValueError, EOFError, NotImplementedError):
        raise invalid_zip() from None
    infos = archive.infolist()
    for info in infos:
        info.filename = _name(info)
    if len(infos) > MAX_ENTRIES or sum(i.file_size for i in infos) > MAX_UNPACKED_BYTES:
        archive.close()
        raise ArchiveTooLarge()
    return archive


def _name(info: zipfile.ZipInfo) -> str:
    """The entry's name; macOS writes UTF-8 without saying so, which reads as cp437."""
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("utf-8")
    except UnicodeError:
        return info.filename


def segments(info: zipfile.ZipInfo) -> list[str] | None:
    """The entry's path as segments, or None if it is unsafe: absolute, with a drive,
    with `..`, or not a regular file (symlink, device)."""
    kind = stat.S_IFMT(info.external_attr >> 16)  # 0 when the tool wrote no type
    if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
        return None
    name = info.filename.replace("\\", "/")
    if name.startswith("/") or (len(name) > 1 and name[1] == ":"):
        return None
    parts = [p for p in name.split("/") if p not in ("", ".")]
    if any(p == ".." for p in parts) or any("\x00" in p for p in parts):
        return None
    return parts


def read_entry(archive: zipfile.ZipFile, info: zipfile.ZipInfo, max_bytes: int) -> bytes | None:
    """The entry's bytes if they are no more than `max_bytes`; None if it is larger.
    Raises `zipfile.BadZipFile` (and friends) for a damaged or lying entry."""
    with archive.open(info) as handle:
        data = handle.read(max_bytes + 1)
    return data if len(data) <= max_bytes else None


UNREADABLE = (
    zipfile.BadZipFile,
    zlib.error,
    OSError,
    ValueError,
    EOFError,
    NotImplementedError,
    RuntimeError,
)
