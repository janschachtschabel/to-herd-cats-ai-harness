"""What an Office file (DOCX, XLSX, PPTX: a ZIP) may hold before a converter opens it
(plan M5 rest, decision 13, task 8). Pure: only the archive's directory is read
(`core/zip_directory.py`), record by record, never an entry.

The sizes are the ones the directory states. An entry that holds more than it states is
no way around them for a reader on `zipfile`, which yields at most the stated size and
then fails the entry's checksum; a converter that unpacks otherwise needs its own
bound (its child's address space)."""

from typing import IO

from app.core import zip_directory

MAX_ENTRIES = 5000
MAX_UNPACKED_BYTES = 200 * 1024 * 1024
# What 5,000 records take with room to spare; a larger directory is not walked.
MAX_DIRECTORY_BYTES = MAX_ENTRIES * 2048


class TooLarge(ValueError):
    """More entries or more unpacked bytes than a converter may take
    (`conversion.too_large`)."""


class Unreadable(ValueError):
    """No archive, or one whose directory contradicts itself: nothing converts it."""


def check(file: IO[bytes]) -> None:
    """Refuse an Office file beyond the bounds; the file is left at its start."""
    try:
        found = zip_directory.directory(file)
        if found.entries > MAX_ENTRIES or found.size > MAX_DIRECTORY_BYTES:
            raise TooLarge
        unpacked = 0
        for record in zip_directory.records(file, found, MAX_ENTRIES):
            unpacked += record.unpacked
            if unpacked > MAX_UNPACKED_BYTES:
                raise TooLarge
    except zip_directory.TooManyEntries:
        raise TooLarge from None
    except zip_directory.NotAZip:
        raise Unreadable from None
    file.seek(0)
