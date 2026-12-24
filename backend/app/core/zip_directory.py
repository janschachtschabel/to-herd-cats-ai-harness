"""The central directory of a ZIP, read without trusting the archive (moved from
`wiki/archive.py` by plan M5 rest, task 8, so a converter's child reads it without the
app's errors, settings or database). Pure.

Nothing the archive declares about itself is trusted: the directory is located from the
end record and walked record by record with bounded memory (`records`); the walk stops
at the entry limit, and a directory whose records disagree with the declared count or
size is no ZIP. An archive with a zip64 locator or an end record asking for zip64 is
none either: no archive the app takes needs it (review M2 S4)."""

import io
import struct
from collections.abc import Iterator
from dataclasses import dataclass
from typing import IO, NamedTuple

_EOCD = b"PK\x05\x06"
_EOCD64_LOCATOR = b"PK\x06\x07"
_RECORD = b"PK\x01\x02"
_RECORD_BYTES = 46
_TAIL = 22 + 0xFFFF  # the record plus the longest comment


class NotAZip(ValueError):
    """No directory, or one that contradicts itself."""


class TooManyEntries(ValueError):
    """More records than the caller's limit."""


@dataclass(frozen=True, slots=True)
class Directory:
    """Where the central directory is (`start`, `size` in bytes) and how many records
    it claims to hold."""

    start: int
    size: int
    entries: int


class Record(NamedTuple):
    name: bytes  # raw
    unpacked: int  # the entry's unpacked size, as declared


def directory(file: IO[bytes]) -> Directory:
    """The central directory as the last end record states it; `NotAZip` when there is
    none, it points outside the file, or the archive uses zip64."""
    file.seek(0, io.SEEK_END)
    length = file.tell()
    base = max(0, length - _TAIL)
    file.seek(base)
    tail = file.read()
    at = tail.rfind(_EOCD)
    if at < 0 or len(tail) - at < 22:
        raise NotAZip
    entries, size, _ = struct.unpack("<HLL", tail[at + 10 : at + 20])
    end = base + at
    # `zipfile` looks for a zip64 locator right before the end record, whatever the end
    # record says; read it there too, in case the tail does not reach back so far.
    file.seek(max(0, end - 20))
    if entries == 0xFFFF or size == 0xFFFFFFFF or file.read(4) == _EOCD64_LOCATOR:
        raise NotAZip
    if size > end:
        raise NotAZip
    return Directory(start=end - size, size=size, entries=int(entries))


def records(file: IO[bytes], found: Directory, limit: int | None) -> Iterator[Record]:
    """Each record of the central directory, read one at a time (memory stays flat
    whatever the directory holds). More than `limit` records is `TooManyEntries`; a
    record that is no record, or a directory whose records do not fill it exactly or do
    not match its declared count, is `NotAZip`."""
    position, end, count = found.start, found.start + found.size, 0
    while position < end:
        file.seek(position)
        header = file.read(_RECORD_BYTES)
        if len(header) < _RECORD_BYTES or header[:4] != _RECORD:
            raise NotAZip
        count += 1
        if limit is not None and count > limit:
            raise TooManyEntries
        (unpacked,) = struct.unpack("<L", header[24:28])
        name_len, extra_len, comment_len = struct.unpack("<HHH", header[28:34])
        yield Record(file.read(name_len), int(unpacked))
        position += _RECORD_BYTES + name_len + extra_len + comment_len
    if position != end or count != found.entries:
        raise NotAZip
