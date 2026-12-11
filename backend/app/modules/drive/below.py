"""The folders above a Drive file and whether it lies below a linked folder (plan M11
decision 7, task 4; task 5 uses it for browsing, task 6 and `locks.py` for the lock of
what lies above): its `parents` first, then up the chain one `files.get` a step, at
most `MAX_STEPS` requests, each answer's parents read as Google gives them. Called
with no transaction open (I5), before the writing transaction; a parent Google no
longer gives this access ends that branch."""

from collections.abc import Collection

from app.modules.drive.client import DriveClient
from app.modules.drive.remote import RemoteFile

MAX_STEPS = 5


async def above(
    client: DriveClient, file: RemoteFile, *, until: Collection[str] = ()
) -> frozenset[str]:
    """Every folder id met walking up from `file` (its parents, theirs, ...) within
    `MAX_STEPS` requests; with `until`, the walk ends as soon as one of those is met."""
    stop = set(until)
    frontier = list(file.parents)
    met = set(frontier)
    seen: set[str] = set()
    asked = 0
    while frontier and not stop.intersection(met) and asked < MAX_STEPS:
        parent = frontier.pop(0)
        if parent in seen:
            continue
        seen.add(parent)
        asked += 1
        found = await client.get(parent)
        if found is not None:
            fresh = [p for p in found.parents if p not in seen]
            frontier += fresh
            met.update(fresh)
    return frozenset(met)


async def below(client: DriveClient, linked_folder_ids: Collection[str], file: RemoteFile) -> bool:
    linked = set(linked_folder_ids)
    if not linked:
        return False
    return bool(linked.intersection(await above(client, file, until=linked)))
