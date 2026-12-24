"""Copying a Drive file as an attachment of a page (plan M5 rest decision 12, task 9):
`POST /api/drive/links/{id}/attachment`. The file as it is at that moment; from then on
it is the page's file like any upload, its conversion included (PDF and Office wait for
the role `convert`), and nothing leads back to Drive.

- Which file: as for the take-over (`fetching.named_below`: the link's own, or one below
  the linked folder). Judged before Google is asked: the count (`limit.count`, 429
  `drive.limited`), the link as every route reads it (404 `drive.link_not_found`, I4),
  `page.edit` on the page (its own 404 or 403), a type that has bytes at all
  (`fetching.copyable_type`, else 422 `drive.copy_unavailable`: Google's own documents
  are taken over as a page instead; judged again on Google's answer).
- Access as for the take-over (`LinkDetails.opening`): the space's connection only for
  a link made through it and a page of that space; then her own. The file's chain is
  read at Google now, never from the last walk.
- At most `HERD_ATTACHMENT_MAX_BYTES` (413 `attachment.too_large`; a size Google states
  beyond it before the file is asked for), written into a spool slice by slice within
  `DOWNLOAD_SECONDS`, never whole in memory; no transaction is open meanwhile (I5, U4).
- Then `AttachmentService.upload`, as for any upload: type by the content (415), virus
  scan, one file per content, `attachment.uploaded`. Its name is the file's, with the
  ending of its type where it has none we know (`filename_of`: Drive needs none, an
  attachment does).
- `_Admission`: the link is still there for her and the connection still hers to use
  (`attaching.may_attach`). Looked at before the file is stored, holding no row, and
  judged once it is, in the transaction that adds the attachment (review M5 RA9-1,
  RA9-3: a store may take seconds): there the connection is read afresh `FOR SHARE` and
  what decides the lock for AI is held (`locks.hold_pages`, `locks.hold_links`). Locked
  (`attachment.no_ai`) when the file counts as locked anywhere or the link's space has
  the policy `none` (`locks.locked_as_copy`, I8, review M5 MB5-4). A lock set after that
  does not reach the copy. A copy refused there leaves its file to the due loop
  (`AttachmentService._store_ahead`). Audit `drive.copied` on the link: ids and the lock
  only (U1)."""

import asyncio
import unicodedata
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from typing import IO

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.config import get_settings
from app.core.errors import ValidationFailed
from app.core.google_api import TooLarge
from app.core.spool import spooled_file
from app.core.uploads import CHUNK, MEMORY_BYTES, PayloadTooLarge
from app.modules.audit.recorder import record
from app.modules.drive import attaching, limit, locks, targets
from app.modules.drive.client import DriveClient
from app.modules.drive.details import LinkDetails, Opened
from app.modules.drive.fetching import Fetching, copyable_type, named_below
from app.modules.drive.link_models import Target, TargetKind
from app.modules.drive.remote import RemoteFile
from app.modules.drive.repository import DriveAccountRepository
from app.modules.drive.targets import Resolved
from app.modules.wiki import filetypes
from app.modules.wiki.attachments import AttachmentService, normal_filename
from app.modules.wiki.models import MAX_FILENAME_CHARS, Attachment, Page

COPIED = "drive.copied"
DOWNLOAD_SECONDS = 60.0

# The ending a file gets whose name has none of the endings an attachment may have.
_ENDINGS = {
    filetypes.PNG: "png",
    filetypes.JPEG: "jpg",
    filetypes.GIF: "gif",
    filetypes.WEBP: "webp",
    filetypes.PDF: "pdf",
    filetypes.ZIP: "zip",
    filetypes.DOCX: "docx",
    filetypes.XLSX: "xlsx",
    filetypes.PPTX: "pptx",
    filetypes.TEXT: "txt",
    filetypes.MARKDOWN: "md",
    filetypes.CSV: "csv",
    filetypes.JSON: "json",
    filetypes.HTML: "html",
}
_ENDING_OF = {kind.mime: ending for kind, ending in _ENDINGS.items()}
_KNOWN = frozenset[str]().union(*(kind.extensions for kind in _ENDINGS))


def copy_unavailable() -> ValidationFailed:
    return ValidationFailed("The file has no bytes to copy", code="drive.copy_unavailable")


def _cut(name: str, limit: int) -> str:
    """At most `limit` characters, not between a letter and its combining marks."""
    end = min(limit, len(name))
    while 0 < end < len(name) and unicodedata.category(name[end]).startswith("M"):
        end -= 1
    return name[: end or limit]


def filename_of(file: RemoteFile) -> str:
    """The attachment's name: the file's, its ending kept or added, at most as long as
    an attachment's may be. Cut as it will be kept: normalising may lengthen a name
    (review M5 RA9-2)."""
    name = normal_filename(file.name)
    ending = filetypes.extension_of(name)
    if ending in _KNOWN:
        name, ending = name[: -len(ending) - 1], name[-len(ending) :]
    else:
        ending = _ENDING_OF.get(file.mime, "")
    if not ending:
        return _cut(name, MAX_FILENAME_CHARS) or file.id
    return f"{_cut(name, MAX_FILENAME_CHARS - len(ending) - 1) or file.id}.{ending}"


async def _chunks(spool: IO[bytes]) -> AsyncIterator[bytes]:
    await asyncio.to_thread(spool.seek, 0)
    while chunk := await asyncio.to_thread(spool.read, CHUNK):
        yield chunk


class Copy:
    def __init__(
        self, session: AsyncSession, between: Callable[[], Awaitable[None]] | None = None
    ) -> None:
        self.session = session
        self.between = between or session.commit
        self.details = LinkDetails(session, self.between)

    async def as_attachment(
        self, actor: Actor, link_id: uuid.UUID, *, page_id: uuid.UUID, file_id: str | None = None
    ) -> Attachment:
        await limit.count(self.session, actor)
        link, _ = await self.details.links.link(actor, link_id)
        target = await targets.editable(self.session, actor, Target(TargetKind.PAGE, page_id))
        named = named_below(link, file_id)
        if named is None and not copyable_type(link.mime):
            raise copy_unavailable()  # as it was attached; judged again on Google's answer
        linked_file = link.file_id
        opened = await self.details.opening(actor, link, own_only=target.space_id != link.space_id)
        if opened is None:
            raise attaching.file_not_found()
        max_bytes = get_settings().attachment_max_bytes
        with spooled_file(MEMORY_BYTES) as spool:

            async def take(client: DriveClient, file: RemoteFile) -> None:
                if not copyable_type(file.mime):
                    raise copy_unavailable()
                try:
                    await client.download_to(file, spool, max_bytes, seconds=DOWNLOAD_SECONDS)
                except TooLarge:
                    raise PayloadTooLarge(code="attachment.too_large") from None

            file, _, chain = await Fetching(self.session, self.between).fetch(
                actor, opened, linked_file, named, take
            )
            admission = _Admission(self.session, self.details, actor, link_id, opened, file, chain)

            attachment = await AttachmentService(self.session).upload(
                actor, page_id, filename_of(file), _chunks(spool), admission=admission
            )
        details = {
            "attachment_id": str(attachment.id),
            "page_id": str(attachment.page_id),
            "space_id": str(attachment.space_id),
            "no_ai": attachment.no_ai,
        }
        await record(self.session, actor, COPIED, "drive_link", link_id, details)
        return attachment


@dataclass(frozen=True)
class _Admission:
    session: AsyncSession
    details: LinkDetails
    actor: Actor
    link_id: uuid.UUID
    opened: Opened
    file: RemoteFile
    chain: frozenset[str]

    async def look(self, page: Page) -> None:
        await self.details.links.link(self.actor, self.link_id)
        await self._connection(page, share=False)

    async def judge(self, page: Page) -> bool:
        org_id = self.actor.org_id
        link, _ = await self.details.links.link(self.actor, self.link_id)
        await locks.hold_pages(self.session, org_id, self.chain)
        await self._connection(page, share=True)
        await locks.hold_links(self.session, org_id, self.chain)
        return await locks.locked_as_copy(self.session, org_id, self.chain, link.space_id)

    async def _connection(self, page: Page, *, share: bool) -> None:
        accounts = DriveAccountRepository(self.session, self.actor.org_id)
        account = await accounts.get(self.opened.account_id, share=share)
        target = Resolved(TargetKind.PAGE, page.id, page.space_id)
        await attaching.may_attach(
            self.session, self.actor, target, account, self.file, linked=True
        )
