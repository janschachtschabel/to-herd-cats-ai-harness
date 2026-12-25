"""Attachments (spec 9): files on a page, read by whoever may read the page, uploaded
and deleted with `page.edit` on it. Attachments of a page in the trash are out of
reach until it is restored; purging a page deletes them.

An upload is read once into a spool (`core/uploads.py`), up to
`HERD_ATTACHMENT_MAX_BYTES` (413 above), and its type decided by the content
(`filetypes.py`, 415). The bytes are stored once per organisation and content, under
a key built from the organisation and the SHA-256 (never from the file name); a file
leaves the storage with the last attachment that uses it. Every file is stored before
its row is judged and added, with no transaction open while the store writes, and is
kept by its tombstone meanwhile (`store_ahead`; audit AU3-3, AU3-6); a download ends
its transaction before it asks the store. A deleted attachment's file stays for a
grace period (a tombstone, `core/storage_tombstones.py`, plan M9 decision 4) and is
removed by the worker if no attachment uses it by then.
"""

import asyncio
import builtins
import unicodedata
import uuid
from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import pagination, virus_scan
from app.core.access import Action, Actor
from app.core.config import get_settings
from app.core.errors import NotFound, ValidationFailed
from app.core.outbox import emit
from app.core.pagination import PageParams, decode_id_cursor, id_page
from app.core.storage import Storage, StoredFileMissing, get_storage
from app.core.storage_tombstones import bury
from app.core.uploads import Spooled, spool
from app.modules.audit.recorder import record
from app.modules.wiki import filetypes
from app.modules.wiki.attachments_repository import AttachmentRepository
from app.modules.wiki.conversion_models import AttachmentConversion
from app.modules.wiki.conversion_repository import ConversionRepository
from app.modules.wiki.conversions import ConversionService
from app.modules.wiki.events import ATTACHMENT_UPLOADED
from app.modules.wiki.models import MAX_FILENAME_CHARS, Attachment, Page
from app.modules.wiki.visibility import PageReader


class Admission(Protocol):
    """What a file from elsewhere needs besides the page's edit right (a Drive file's
    copy, `drive/copying.py`), asked with the page it goes to; either may refuse."""

    async def look(self, page: Page) -> None:
        """Before anything is stored, holding no row: a refusal known now stores nothing."""

    async def judge(self, page: Page) -> bool:
        """Once the file is stored, in the transaction that adds its row, under the locks
        that keep the answer true until then: whether it is locked for AI from the start."""


@dataclass(frozen=True, slots=True)
class StoredAhead:
    """A file in the storage that no row names yet (`AttachmentService.store_ahead`)."""

    filename: str
    mime: str
    size: int
    sha256: str
    key: str


def attachment_not_found() -> NotFound:
    return NotFound(code="attachment.not_found")


def normal_filename(raw: str) -> str:
    """NFC, control characters as spaces, path separators as `_`, trimmed."""
    name = unicodedata.normalize("NFC", raw)
    name = "".join(" " if unicodedata.category(c) in ("Cc", "Zl", "Zp") else c for c in name)
    return name.replace("/", "_").replace("\\", "_").strip()


def clean_filename(raw: str) -> str:
    """The name to keep (`normal_filename`); 422 if nothing is left or it is too long."""
    name = normal_filename(raw)
    if not name or len(name) > MAX_FILENAME_CHARS:
        raise ValidationFailed(code="attachment.filename_invalid")
    return name


def storage_key(org_id: uuid.UUID, sha256: str) -> str:
    return f"attachments/{org_id}/{sha256}"


class AttachmentService:
    def __init__(self, session: AsyncSession, storage: Storage | None = None) -> None:
        self.session = session
        self.reader = PageReader(session)
        self.storage = storage or get_storage()

    def repo(self, actor: Actor) -> AttachmentRepository:
        return AttachmentRepository(self.session, self.reader.scope(actor))

    async def upload(
        self,
        actor: Actor,
        page_id: uuid.UUID,
        filename: str,
        stream: AsyncIterator[bytes],
        *,
        admission: Admission | None = None,
    ) -> Attachment:
        """The upload route's: rights first, so nothing is read from someone who may
        not upload. The request's body is then read with no transaction open (no
        pooled connection held, however slowly it arrives), see `add`. Emits
        `attachment.uploaded` (ids only; an import's attachments emit nothing)."""
        await self._editable(actor, page_id)
        await self.session.commit()
        attachment = await self.add(actor, page_id, filename, stream, admission=admission)
        await emit(
            self.session,
            type=ATTACHMENT_UPLOADED,
            actor=actor,
            space_id=attachment.space_id,
            subject_type="attachment",
            subject_id=attachment.id,
            payload={"attachment_id": str(attachment.id), "page_id": str(attachment.page_id)},
        )
        return attachment

    async def add(
        self,
        actor: Actor,
        page_id: uuid.UUID,
        filename: str,
        stream: AsyncIterator[bytes],
        *,
        admission: Admission | None = None,
    ) -> Attachment:
        """Read `stream`, scan it (the optional virus scan, before anything is stored),
        check the rights (again) and the admission's `look`, store the file outside any
        transaction (the caller's is committed), then judge the rights and the admission
        in the transaction that adds the row (`add_stored`)."""
        name = clean_filename(filename)
        settings = get_settings()
        limit = settings.attachment_max_bytes
        with await spool(stream, limit, code="attachment.too_large") as body:
            await virus_scan.scan(settings, body.chunks())
            page = await self._editable(actor, page_id)
            mime = await _mime(body, name)
            if admission is not None:
                await admission.look(page)
            stored = await self._store(actor, name, mime, body)
        return await self.add_stored(actor, page_id, stored, admission=admission)

    async def store_ahead(
        self, actor: Actor, filename: str, stream: AsyncIterator[bytes], *, scan: bool = False
    ) -> StoredAhead:
        """Store a file no row names yet: an import's entry (rights and the virus scan of
        the whole archive are the import's) or a vault's file (`scan`; the rights are the
        vault's). 415, 413 and 422 as for an upload; the caller's transaction is
        committed."""
        name = clean_filename(filename)
        limit = get_settings().attachment_max_bytes
        with await spool(stream, limit, code="attachment.too_large") as body:
            if scan:
                await virus_scan.scan(get_settings(), body.chunks())
            return await self._store(actor, name, await _mime(body, name), body)

    async def add_stored(
        self,
        actor: Actor,
        page_id: uuid.UUID,
        stored: StoredAhead,
        *,
        admission: Admission | None = None,
        no_ai: bool = False,
        vault_path: str | None = None,
        attachment_id: uuid.UUID | None = None,
    ) -> Attachment:
        """The row of a file stored ahead, in the caller's transaction, judged by the
        rights as they are now; `no_ai`: locked for AI from the start, as an `admission`
        may demand too. A file the worker converts to Markdown gets its conversion row
        `queued` here (`conversions.py`)."""
        page = await self._editable(actor, page_id)
        if admission is not None:
            no_ai = await admission.judge(page) or no_ai
        attachment = await self.repo(actor).add(
            Attachment(
                id=attachment_id,
                org_id=actor.org_id,
                space_id=page.space_id,
                page_id=page.id,
                filename=stored.filename,
                mime=stored.mime,
                size=stored.size,
                sha256=stored.sha256,
                storage_key=stored.key,
                no_ai=no_ai,
                vault_path=vault_path,
                uploaded_by_type=actor.principal.type,
                uploaded_by_id=actor.principal.id,
            )
        )
        await ConversionService(self.session).enqueue(attachment)
        details = {"page_id": str(page.id), "filename": stored.filename, "size": stored.size}
        await record(
            self.session, actor, "attachment.uploaded", "attachment", attachment.id, details
        )
        return attachment

    async def _store(self, actor: Actor, name: str, mime: str, body: Spooled) -> StoredAhead:
        """Store the file before its row is judged, with no transaction open while the
        store writes. Its tombstone is committed first: if the row is then refused, or
        the process dies, the worker lets the file go after the grace, as a deleted
        attachment's; if the row is added, the file is in use and only the tombstone
        goes. The young tombstone also keeps the worker off the file meanwhile, so
        the content's lock is not needed."""
        key = storage_key(actor.org_id, body.sha256)
        await bury(self.session, actor.org_id, [key])
        await self.session.commit()
        await self.storage.put(key, body.chunks(), size=body.size, sha256=body.sha256)
        return StoredAhead(name, mime, body.size, body.sha256, key)

    async def _editable(self, actor: Actor, page_id: uuid.UUID) -> Page:
        page = await self.reader.readable(actor, page_id)
        await self.reader.require_in_space(actor, Action.PAGE_EDIT, page)
        return page

    async def list(
        self, actor: Actor, page_id: uuid.UUID, params: PageParams
    ) -> pagination.Page[Attachment]:
        page = await self.reader.readable(actor, page_id)
        after = decode_id_cursor(params.cursor) if params.cursor else None
        rows = await self.repo(actor).page(page.id, after, params.limit + 1)
        return id_page(rows, params.limit, lambda a: a.id)

    async def conversions(
        self, attachments: builtins.list[Attachment]
    ) -> Mapping[uuid.UUID, AttachmentConversion]:
        """The conversion rows of attachments the caller has read (one query)."""
        return await ConversionRepository(self.session).of_attachments([a.id for a in attachments])

    async def open(
        self, actor: Actor, attachment_id: uuid.UUID
    ) -> tuple[Attachment, AsyncIterator[bytes]]:
        """The attachment and its bytes. The transaction ends before the store is asked:
        no pooled connection waits for it, nor for the reader (audit AU3-3)."""
        attachment, _ = await self._reachable(actor, attachment_id)
        await self.session.commit()
        try:
            return attachment, await self.storage.open(attachment.storage_key)
        except StoredFileMissing:
            raise attachment_not_found() from None

    async def delete(self, actor: Actor, attachment_id: uuid.UUID) -> None:
        attachment, page = await self._reachable(actor, attachment_id)
        await self.reader.require_in_space(actor, Action.PAGE_EDIT, page)
        attachments = self.repo(actor)
        await attachments.delete(attachment)
        await self._drop_unused(actor, [attachment])
        details = {"page_id": str(page.id), "filename": attachment.filename}
        await record(
            self.session, actor, "attachment.deleted", "attachment", attachment.id, details
        )

    async def purge_pages(self, actor: Actor, page_ids: builtins.list[uuid.UUID]) -> None:
        """For pages about to be deleted for good: their attachments and the files no
        other attachment uses. The caller has checked the right to purge."""
        gone = await self.repo(actor).delete_of_pages(page_ids)
        await self._drop_unused(actor, gone)

    async def _drop_unused(self, actor: Actor, gone: builtins.list[Attachment]) -> None:
        """The files of deleted rows get a tombstone in this transaction; the due loop
        removes each after the grace period if no attachment uses it then
        (`core/storage_tombstones.py`, `attachment_files.blob_in_use`), so a backup's
        snapshot finds every file of its rows."""
        await bury(self.session, actor.org_id, (storage_key(actor.org_id, a.sha256) for a in gone))

    async def _reachable(self, actor: Actor, attachment_id: uuid.UUID) -> tuple[Attachment, Page]:
        """The attachment and its page if the actor may read the page; otherwise the
        same 404 as for an unknown id."""
        attachment = await self.repo(actor).get(attachment_id)
        if attachment is None:
            raise attachment_not_found()
        try:
            page = await self.reader.readable(actor, attachment.page_id)
        except NotFound:
            raise attachment_not_found() from None
        return attachment, page


async def _mime(body: Spooled, name: str) -> str:
    """The type the content has, as allowed for `name` (415 otherwise)."""
    kind = await asyncio.to_thread(filetypes.detect, body.head, body.text, body.file, name)
    return kind.mime
