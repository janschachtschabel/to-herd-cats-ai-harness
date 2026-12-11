"""The walk of a linked folder (plan M11 decision 9, task 5): which folders lie below it,
level by level, so that the search can name them without walking.

`folders_under(client, folder_id)` lists the subfolders of each level (`files.list`
with `mimeType = folder` and `in parents`, the level's folders packed into requests of
at most 40, `ids.pack`), at most `CALLS` (20) requests and `SECONDS` (20) seconds in
all, at most `MAX_FOLDERS` (200) folders, the folder itself counted, and `MAX_DEPTH`
(5) levels below it. It runs with no transaction open (I5): on attaching a folder
(`links.attach`) and on "Ordner neu einlesen" (`details.LinkDetails.rewalk`), never in
a search. Whatever stops it early with more to find (a budget, a folder gone meanwhile,
any failure at Google) makes it `truncated`; it never raises for Google's sake and
keeps what it found. The answer holds ids only (I1)."""

import asyncio
from dataclasses import dataclass
from datetime import datetime

from app.core.clock import Clock, SystemClock
from app.core.google_api import GoogleError
from app.modules.drive import ids
from app.modules.drive.client import DriveClient
from app.modules.drive.remote import Listing

CALLS = 20
SECONDS = 20.0
MAX_FOLDERS = 200
MAX_DEPTH = 5
CLOCK: Clock = SystemClock()


@dataclass(frozen=True, slots=True)
class Walked:
    """The folder and those below it (the folder first), whether more were left, when
    the walk ended."""

    ids: tuple[str, ...]
    truncated: bool
    at: datetime


class _Stop(Exception):
    """The budget ran out, or Google failed: keep what was found."""


class _Walk:
    def __init__(self, client: DriveClient, folder_id: str, calls: int, seconds: float) -> None:
        self.client = client
        self.found = [folder_id]
        self.seen = {folder_id}
        self.calls = calls
        loop = asyncio.get_running_loop()
        self.deadline = loop.time() + seconds
        self.loop = loop
        self.truncated = False

    async def level(self, folders: list[str], depth: int) -> list[str]:
        """The folders directly below `folders` (at `depth` + 1), new ones only."""
        below: list[str] = []
        for request in ids.pack(folders, ids.fits_subfolders):
            page: str | None = None
            while True:
                listing = await self._ask(request, page)
                if listing is None:  # one of them went meanwhile
                    self.truncated = True
                    break
                for file in listing.files:
                    if not file.is_folder or file.id in self.seen:
                        continue
                    if depth + 1 > MAX_DEPTH or len(self.found) >= MAX_FOLDERS:
                        raise _Stop
                    self.seen.add(file.id)
                    self.found.append(file.id)
                    below.append(file.id)
                if listing.next_page is None:
                    break
                page = listing.next_page
        return below

    async def _ask(self, request: list[str], page: str | None) -> Listing | None:
        if self.calls <= 0 or self.loop.time() >= self.deadline:
            raise _Stop
        self.calls -= 1
        try:
            async with asyncio.timeout_at(self.deadline):
                return await self.client.subfolders(request, page)
        except (TimeoutError, GoogleError):
            raise _Stop from None


async def folders_under(
    client: DriveClient, folder_id: str, *, calls: int = CALLS, seconds: float = SECONDS
) -> Walked:
    walk = _Walk(client, ids.file_id(folder_id), calls, seconds)
    level, depth = [folder_id], 0
    try:
        while level:
            level = await walk.level(level, depth)
            depth += 1
    except _Stop:
        return Walked(tuple(walk.found), True, CLOCK.now())
    return Walked(tuple(walk.found), walk.truncated, CLOCK.now())
