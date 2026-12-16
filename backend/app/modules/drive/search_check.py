"""The search's live check of what it found through a space's connection (plan M11
decision 7, I3; review M11 R5-4): a request names the folders a link's last walk found
(`drive_link.folder_ids`), and a folder moved out of the linked folder since would
otherwise still give its files to every reader of the space.

`still_below(client, roots, calls)` takes the folders that hold hits (each with the
linked folder it must lie below) and answers which still do: a folder is its linked
folder itself, or the chain of its `parents` reaches it within `MAX_DEPTH` (5, the
walk's depth) steps up, one `files.get` a folder asked, each folder asked at most once
per call (shared between the chains), at most `calls` in all (`CALLS`, 40). A folder
Google no longer gives this access ends its branch. What the budget leaves unjudged is
`unjudged` (its hits are dropped and the answer is `truncated`). A personal
connection needs no check: its owner reaches her own files anyway. Runs with no
transaction open (I5); waiting and a refused access raise as the client's calls do.

`chain_to(up, file, root)` (task 17's `search_drive`, review M11 R17-3): a hit's live
chain for its lock, the file and every folder met walking up from its parents to its
linked folder `root` (kept) or to the top of Drive, at most `MAX_DEPTH` levels, on an
`Up` shared by a call's hits (its budget theirs); None when the budget or the depth
leaves it unjudged."""

from collections.abc import Mapping
from dataclasses import dataclass

from app.modules.drive.client import DriveClient
from app.modules.drive.remote import RemoteFile

CALLS = 40
MAX_DEPTH = 5


@dataclass(frozen=True, slots=True)
class Checked:
    below: frozenset[str]  # the folders that still lie below their linked folder
    unjudged: bool  # the budget left some unjudged


class Up:
    def __init__(self, client: DriveClient, calls: int) -> None:
        self.client = client
        self.left = calls
        self.parents: dict[str, tuple[str, ...]] = {}

    async def of(self, folder: str) -> tuple[str, ...] | None:
        """The folder's parents (none when Google no longer gives it); None when the
        budget is spent."""
        if folder in self.parents:
            return self.parents[folder]
        if self.left <= 0:
            return None
        self.left -= 1
        found = await self.client.get(folder)
        self.parents[folder] = found.parents if found is not None else ()
        return self.parents[folder]


async def still_below(client: DriveClient, roots: Mapping[str, str], calls: int = CALLS) -> Checked:
    up = Up(client, calls)
    below: set[str] = set()
    unjudged = False
    for folder in sorted(roots):
        root = roots[folder]
        level, seen, spent = {folder}, {folder}, False
        for _ in range(MAX_DEPTH + 1):
            if root in level:
                below.add(folder)
                break
            upper: set[str] = set()
            for item in sorted(level):
                parents = await up.of(item)
                if parents is None:
                    spent = True
                    break
                upper.update(p for p in parents if p not in seen)
            if spent:
                unjudged = True
                break
            seen |= upper
            level = upper
            if not level:
                break
    return Checked(frozenset(below), unjudged)


async def chain_to(up: Up, file: RemoteFile, root: str) -> frozenset[str] | None:
    chain = {file.id, *file.parents}
    level = set(file.parents) - {root}
    for _ in range(MAX_DEPTH):
        if not level:
            return frozenset(chain)
        upper: set[str] = set()
        for item in sorted(level):
            parents = await up.of(item)
            if parents is None:
                return None
            upper.update(p for p in parents if p not in chain)
        chain |= upper
        level = upper - {root}
    return frozenset(chain) if not level else None
