"""Proofs of the M11 task 4 review (`.superpowers/sdd/m11/review-task-4.md`).

R4-1: the lock for AI needs `drive.moderate`, but detaching needs only the target's edit
right, and a lock lives on the link alone: an editor without `drive.moderate` detaches
the locked link and attaches the same file again, unlocked, so agents see it again."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.drive.link_models import DriveLink
from app.modules.drive.sight import for_agents_sql
from tests.factories_dms import People
from tests.factories_drive import LINKS, REPORT, LinkedFile, linked_file, target_links
from tests.factories_drive_accounts import (
    _drive_stub,
    _oauth_stub,
    drive_app,
    drive_egress,
    drive_google,
    drive_stub,
    oauth_stub,
    public_url,
)

__all__ = [
    "_drive_stub",
    "_oauth_stub",
    "drive_app",
    "drive_egress",
    "drive_google",
    "drive_stub",
    "linked_file",
    "oauth_stub",
    "public_url",
]


async def _for_agents(session: AsyncSession, org_id: uuid.UUID) -> set[str]:
    stmt = select(DriveLink.file_id).where(for_agents_sql(org_id))
    return set(await session.scalars(stmt))


async def test_an_editor_cannot_lift_the_lock_for_ai_by_detaching_and_attaching_again(
    people: People, linked_file: LinkedFile, session: AsyncSession
) -> None:
    org_id = people.users["alice"].org_id
    link = linked_file.link
    locked = await people.bob.patch(  # bob moderates the space
        f"{LINKS}/{link['id']}", json={"no_ai": True, "version": link["version"]}
    )
    assert locked.status_code == 200, locked.text
    assert REPORT not in await _for_agents(session, org_id)
    # alice edits the ticket but holds no `drive.moderate`: she cannot lift the lock ...
    refused = await people.alice.patch(
        f"{LINKS}/{link['id']}", json={"no_ai": False, "version": locked.json()["version"]}
    )
    assert refused.status_code == 403, refused.text
    # ... and no other way of hers lifts it either.
    await people.alice.delete(f"{LINKS}/{link['id']}")
    await people.alice.post(
        target_links("ticket", linked_file.ticket["number"]),
        json={"account_id": linked_file.alice_account, "file_id": REPORT},
    )
    assert REPORT not in await _for_agents(session, org_id)
