"""Taking a Drive file over as a page (plan M11 decision 10, task 6): `POST
/api/drive/links/{id}/page`. A copy at that moment, made a draft of a page in a space
where she holds `page.create`, carrying a link to its source.

- Which file: the link's own, or (`file_id`) one below the linked folder. The link as
  every route reads it (unseen target: 404 `drive.link_not_found`, I4); counted with
  the details (`limit.count`, 429 `drive.limited`); `page.create` in the page's space
  judged before Google is asked. A file named below must lie below the linked folder
  now: its chain of `parents` checked at Google (`below.below`, at most five steps),
  never by the last walk's `drive_link.folder_ids` (review M11 R5-4); a link to a file
  naming another is 422 `drive.not_a_folder`.
- Access as for the details (`LinkDetails.opening`: the space's connection only for a
  link made through it, with `drive.read` there; then her own), except that a page in
  another space than the link's is only ever made through her own connection (what a
  space's connection reaches stays in its space, decision 7). None that opens it, or a
  file gone, or one not below: 404 `drive.file_not_found`.
- What converts: `takeover.CONVERTERS` (else 422 `drive.conversion_unavailable`,
  before the file is read); at most `HERD_DRIVE_READ_MAX_BYTES` (413
  `drive.file_too_large`). Google is asked with no transaction open (I5).
- The write, in one transaction after Google: the page (`PageService.create` as a
  draft, version source `import`, `page.create` judged again), titled by the file's
  name, locked for AI (`no_ai`) when the link counts as locked: its own lock, its
  page's, or any link of the linked file or the file taken over locked anywhere in the
  organisation (I8: the lock follows the file into the page); then the source link at
  the new page through the connection that opened the file (`LinkStore.store`,
  `linked`; locked alike), and the audit `drive.taken_over` (ids and the lock only,
  I1). `truncated`: the page holds less than the file (a sheet's 500 rows, a page's
  200,000 characters)."""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.config import get_settings
from app.core.google_api import GoogleError, NotAuthorized
from app.core.html_writer import clean
from app.modules.audit.recorder import record
from app.modules.drive import attaching, ids, limit, reaching, takeover
from app.modules.drive.below import below
from app.modules.drive.client import FileUnavailable
from app.modules.drive.details import LinkDetails, Opened, not_a_folder, tell_refused
from app.modules.drive.link_models import DriveLink, Target, TargetKind
from app.modules.drive.link_repository import LinkRepository
from app.modules.drive.link_store import LinkStore
from app.modules.drive.links import ProviderFailed
from app.modules.drive.remote import RemoteFile
from app.modules.drive.takeover import Markdown, convertible, text_of, unavailable
from app.modules.wiki.models import MAX_TITLE_CHARS, Page, VersionSource
from app.modules.wiki.service import PageService

TAKEN_OVER = "drive.taken_over"


@dataclass(frozen=True, slots=True)
class TakenOver:
    page: Page
    link: DriveLink
    truncated: bool


def title_of(file: RemoteFile) -> str:
    title = " ".join(clean(file.name).split())[:MAX_TITLE_CHARS].strip()
    return title or file.id


class TakeOver:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit
        self.details = LinkDetails(session, self.between)

    async def as_page(
        self,
        actor: Actor,
        link_id: uuid.UUID,
        *,
        space_id: uuid.UUID,
        parent_id: uuid.UUID | None = None,
        file_id: str | None = None,
    ) -> TakenOver:
        await limit.count(self.session, actor)
        link, _ = await self.details.links.link(actor, link_id)
        await require(self.session, actor, Action.PAGE_CREATE, space_id)
        named = ids.file_id(file_id) if file_id not in (None, link.file_id) else None
        if named is not None and not link.is_folder:
            raise not_a_folder()
        if named is None and (link.is_folder or link.mime not in takeover.CONVERTERS):
            raise unavailable()  # as it was attached; judged again on Google's answer
        linked_file = link.file_id
        opened = await self.details.opening(actor, link, own_only=space_id != link.space_id)
        if opened is None:
            raise attaching.file_not_found()
        file, text = await self._read(actor, opened, linked_file, named)
        return await self._write(
            actor, link_id, linked_file, opened, file, text, space_id, parent_id
        )

    async def _read(
        self, actor: Actor, opened: Opened, linked_file: str, named: str | None
    ) -> tuple[RemoteFile, Markdown]:
        """The file and its text, asked with no transaction open."""
        client = reaching.client(opened.access)
        try:
            file: RemoteFile | None = opened.file
            if named is not None:
                if not opened.file.is_folder:
                    raise not_a_folder()
                file = await client.get(named)
                if file is None or not await below(client, {linked_file}, file):
                    raise attaching.file_not_found()
            assert file is not None
            if not convertible(file):
                raise unavailable()
            return file, await text_of(client, file, get_settings().drive_read_max_bytes)
        except FileUnavailable:
            raise attaching.file_not_found() from None
        except NotAuthorized as refused:
            await tell_refused(self.session, actor, [(opened.account_id, refused.code)])
            await self.between()
            raise attaching.file_not_found() from None
        except GoogleError as failed:
            raise ProviderFailed(code=failed.code) from None

    async def _write(
        self,
        actor: Actor,
        link_id: uuid.UUID,
        linked_file: str,
        opened: Opened,
        file: RemoteFile,
        text: Markdown,
        space_id: uuid.UUID,
        parent_id: uuid.UUID | None,
    ) -> TakenOver:
        links = LinkRepository(self.session, actor.org_id)
        locked = await links.any_locked([linked_file, file.id])
        page = await PageService(self.session).create(
            actor,
            space_id,
            parent_id,
            title_of(file),
            text.text,
            source=VersionSource.IMPORT,
            no_ai=locked,
        )
        made = await LinkStore(self.session).store(
            actor,
            Target(TargetKind.PAGE, page.id),
            opened.account_id,
            file,
            below=False,
            linked=True,
            no_ai=locked,
        )
        details = {
            "page_id": str(page.id),
            "space_id": str(space_id),
            "link_id": str(made.id),
            "no_ai": locked,
        }
        await record(self.session, actor, TAKEN_OVER, "drive_link", link_id, details)
        return TakenOver(page, made, text.truncated)
