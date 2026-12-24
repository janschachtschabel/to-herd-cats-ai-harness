"""Writing a Drive link (plan M11 decision 7, task 4), in one transaction after Google
was asked: the target held first (`targets.editable(lock=True)`, M11's lock order:
target before `drive_link`), the connection read afresh `FOR SHARE` (as the database
holds it now, not as the session read it before Google was asked: paused, to be
connected again or gone is 404 `drive.file_not_found`, review M11 R4-2; target →
`drive_account` → `drive_link`, as no path holding a connection takes a target) and
judged again with the file (`attaching.may_attach`), then:

- the target's link to the same file with no connection (its connection went) is
  bound anew to this one: the file's title, type and kind as Google says them now,
  `via_space` as this connection is, `version` + 1, no 409 (decision 3);
- any other link of the target to the file: 409 `drive.link_exists`;
- beyond `MAX_PER_TARGET` (a page or ticket) or `MAX_ON_SPACE` (the space itself),
  counted under the target's lock: 409 `drive.link_limit`;
- else a new link (`drive_link.created`, and the ticket's timeline).

A folder's link keeps what its walk found (`note_walk`, task 5)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.errors import Conflict
from app.modules.drive import live
from app.modules.drive.attaching import may_attach
from app.modules.drive.link_models import (
    MAX_ON_SPACE,
    MAX_PER_TARGET,
    TITLE_MAX,
    DriveLink,
    Target,
    TargetKind,
)
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.remote import RemoteFile
from app.modules.drive.repository import DriveAccountRepository
from app.modules.drive.targets import Resolved, editable
from app.modules.drive.walk import Walked


def title_of(file: RemoteFile) -> str:
    return file.name[:TITLE_MAX]


def note_walk(link: DriveLink, walked: Walked | None) -> None:
    """What a walk of the link's folder found (task 5); nothing without one."""
    if walked is not None and link.is_folder:
        link.folder_ids = list(walked.ids)
        link.walked_at = walked.at
        link.walk_truncated = walked.truncated


async def room(
    links: LinkRepository, resolved: Resolved, file_id: str, *, lock: bool = True
) -> DriveLink | None:
    """Whether the target takes a link to the file: its orphaned link to it (to bind
    anew), else None; 409 `drive.link_exists` or `drive.link_limit` when it takes none.
    Without `lock` a look only (before a folder's walk, review M11 R5-2: a refused
    attachment asks Google for nothing more); the store judges again under the lock."""
    found = await links.of_file(resolved.kind, resolved.id, file_id, lock=lock)
    if found is not None:
        if found.account_id is not None:
            raise Conflict(code="drive.link_exists")
        return found
    limit = MAX_ON_SPACE if resolved.kind == TargetKind.SPACE else MAX_PER_TARGET
    if await links.count(resolved.kind, resolved.id) >= limit:
        raise Conflict(code="drive.link_limit", details={"limit": limit})
    return None


class LinkStore:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def store(
        self,
        actor: Actor,
        target: Target,
        account_id: uuid.UUID,
        file: RemoteFile,
        *,
        below: bool,
        no_ai: bool = False,
        walked: Walked | None = None,
        linked: bool = False,
    ) -> DriveLink:
        session = self.session
        resolved = await editable(session, actor, target, lock=True)
        account = await DriveAccountRepository(session, actor.org_id).get(account_id, share=True)
        await may_attach(session, actor, resolved, account, file, found_below=below, linked=linked)
        assert account is not None
        via_space = account.space_id is not None
        links = LinkRepository(session, actor.org_id)
        found = await room(links, resolved, file.id)
        if no_ai:
            await links.hold_file(file.id)  # a copy being judged sees the lock (RA9-1)
        if found is not None:
            found.account_id, found.via_space = account.id, via_space
            found.title, found.mime, found.is_folder = title_of(file), file.mime, file.is_folder
            found.no_ai = found.no_ai or no_ai
            note_walk(found, walked)
            found.version += 1
            await session.flush()
            await live.announce(session, actor, live.UPDATED, found)
            return found
        made = await links.add(
            DriveLink(
                org_id=actor.org_id,
                space_id=resolved.space_id,
                page_id=resolved.id if resolved.kind == TargetKind.PAGE else None,
                ticket_id=resolved.id if resolved.kind == TargetKind.TICKET else None,
                space_target=resolved.kind == TargetKind.SPACE,
                account_id=account.id,
                via_space=via_space,
                file_id=file.id,
                title=title_of(file),
                mime=file.mime,
                is_folder=file.is_folder,
                no_ai=no_ai,
                added_by_type=actor.principal.type.value,
                added_by_id=actor.principal.id,
            )
        )
        note_walk(made, walked)
        await session.flush()
        await live.announce(session, actor, live.CREATED, made, resolved.ticket)
        return made
