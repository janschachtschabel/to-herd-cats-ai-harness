"""Whether a Drive file counts as locked for AI (I8; plan M11 decision 7, review M11
R6-1): the file or any folder above it is locked anywhere in the organisation. One
rule for every path that turns a file's content into something agents may read (task
6's take-over, the copy as an attachment, task 17's `read_drive_file`).

- `chain_of` (Google, no transaction open, I5): the file and the folders above it
  (`below.above`: its parents and theirs, at most `below.MAX_STEPS` `files.get`).
- `locked_chain` (the database): a link of any id of the chain locked for AI (its own
  lock or its page's), or a locked folder link whose last walk (`folder_ids`) holds one
  of them; so a locked folder further up than the live walk reaches still counts as
  far as its own walk went down. A lock deeper than both is not seen (said in
  `docs/DRIVE.md`).
- `locked_as_copy`: whether what is made of the file here (a page, an attachment) is
  locked for AI: `locked_chain`, or the policy `none` of the space of the link it is
  taken through (review M5 MB5-4, as an attachment's page, RA4-4): what AI may not read
  there does not open by lying elsewhere. Only that link's space, and the policy as
  committed now: its row is not held, as a change of the policy holds it while it waits
  for other writers. A policy changed later does not reach the copy.
- `hold_pages` and `hold_links`, before `locked_chain` in a transaction that writes the
  copy (review M5 RA9-1): what decides the answer is held `FOR SHARE` until the commit,
  so a lock being set is waited for and seen, and one set later waits until the copy is
  there. In two steps for M11's lock order: pages (targets), then the connection, then
  the links."""

import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive.below import above
from app.modules.drive.client import DriveClient
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.remote import RemoteFile


async def chain_of(client: DriveClient, file: RemoteFile) -> frozenset[str]:
    """`file`'s id and every folder above it."""
    return frozenset({file.id}) | await above(client, file)


async def hold_pages(session: AsyncSession, org_id: uuid.UUID, chain: Collection[str]) -> None:
    await LinkRepository(session, org_id).hold_pages_reaching(sorted(chain))


async def hold_links(session: AsyncSession, org_id: uuid.UUID, chain: Collection[str]) -> None:
    await LinkRepository(session, org_id).hold_reaching(sorted(chain))


async def locked_chain(session: AsyncSession, org_id: uuid.UUID, chain: Collection[str]) -> bool:
    return await LinkRepository(session, org_id).any_locked(sorted(chain))


async def locked_as_copy(
    session: AsyncSession, org_id: uuid.UUID, chain: Collection[str], space_id: uuid.UUID
) -> bool:
    if await locked_chain(session, org_id, chain):
        return True
    return await LinkRepository(session, org_id).closed_to_ai(space_id)
