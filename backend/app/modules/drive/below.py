"""Whether a file lies below a linked folder (plan M11 decision 7, task 4; task 5 uses
it for browsing): its `parents` first, then up the chain one `files.get` a step, at
most `MAX_STEPS` requests, each answer's parents read as Google gives them. Called
with no transaction open (I5), before the writing transaction; a parent Google no
longer gives this access ends that branch."""

from collections.abc import Collection

from app.modules.drive.client import DriveClient
from app.modules.drive.remote import RemoteFile

MAX_STEPS = 5


async def below(client: DriveClient, linked_folder_ids: Collection[str], file: RemoteFile) -> bool:
    linked = set(linked_folder_ids)
    if not linked:
        return False
    frontier = list(file.parents)
    seen: set[str] = set()
    asked = 0
    while frontier:
        if linked.intersection(frontier):
            return True
        if asked >= MAX_STEPS:
            return False
        parent = frontier.pop(0)
        if parent in seen:
            continue
        seen.add(parent)
        asked += 1
        found = await client.get(parent)
        if found is not None:
            frontier += [p for p in found.parents if p not in seen]
    return False
