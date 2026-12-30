"""A space written as a bundle in the Open Knowledge Format into a ZIP: one concept a page,
its files, `index.md` in every folder and `log.md` at the root.

As with a vault the tree is read once; pages and files follow in batches, each judged anew
by the rights of then and read in a transaction that ends before the store is asked. What
the reader does not see is in no text, listing or log. People and agents are named by
their id alone. In a space whose AI policy is `none` everything counts as locked."""

import asyncio
import uuid
import zipfile
from datetime import UTC, date
from itertools import batched

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Action, Actor, require
from app.core.principal import PrincipalType
from app.core.storage import Storage
from app.modules.tags.models import SubjectType
from app.modules.tags.repository import tag_repository
from app.modules.wiki.export_files import copy_stored
from app.modules.wiki.models import PageStatus, VersionSource
from app.modules.wiki.okf import index
from app.modules.wiki.okf.bundle import INDEX, LOG
from app.modules.wiki.okf.concept import description, write_concept
from app.modules.wiki.okf.links import to_okf
from app.modules.wiki.okf.paths import NOTE, FileRow, Paths
from app.modules.wiki.okf.repository import OkfRepository, Written
from app.modules.wiki.visibility import PageReader
from app.version import app_version

BATCH = 100
LOGGED = 500  # versions the log looks back


def _made(written: Written | None) -> tuple[str, str] | None:
    """Who made the text and when; None for one brought by an import, which may say so
    itself."""
    if written is None or written.source == VersionSource.IMPORT:
        return None
    if written.author_type == PrincipalType.USER:
        by = f"human:{written.author_id}"
    elif written.author_type == PrincipalType.AGENT:
        by = f"process:{written.author_id}"
    else:
        by = "process:system"
    return by, written.at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class OkfExport:
    def __init__(
        self, session: AsyncSession, actor: Actor, space_id: uuid.UUID, storage: Storage
    ) -> None:
        self.session, self.actor, self.space_id = session, actor, space_id
        self.storage = storage
        self.rows = OkfRepository(session, actor, space_id)

    async def write(self, zipped: zipfile.ZipFile, name: str) -> None:
        """`name`: the space's."""
        files = [FileRow(f.id, f.page_id, f.filename) for f in await self.rows.files()]
        paths = Paths.of(await self.rows.named(), files)
        written = await self._pages(zipped, paths)
        locked = await self._files(zipped, paths)
        await self._reserved(zipped, name, paths, written, locked)

    async def _pages(self, zipped: zipfile.ZipFile, paths: Paths) -> dict[uuid.UUID, str]:
        """What each page written says about itself."""
        said: dict[uuid.UUID, str] = {}
        for ids in batched(paths.page, BATCH, strict=False):
            closed = await self._closed()
            pages = await self.rows.contents(list(ids))
            newest = await self.rows.newest(list(ids))
            tags = await tag_repository(self.session, self.actor).tags_for(
                SubjectType.PAGE, list(ids)
            )
            await self.session.commit()
            for page in pages:
                at = paths.page[page.id] + NOTE
                text = write_concept(
                    page.title,
                    to_okf(page.content_md, at, paths),
                    properties=page.properties,
                    tags=[tag.name for tag in tags.get(page.id, [])],
                    draft=page.status == PageStatus.DRAFT,
                    locked=closed or page.no_ai,
                    generated=_made(newest.get(page.id)),
                )
                await asyncio.to_thread(zipped.writestr, at, text)
                said[page.id] = description(page.properties) or index.first_words(page.content_md)
        return said

    async def _files(self, zipped: zipfile.ZipFile, paths: Paths) -> list[str]:
        """The files written that are closed to AI."""
        locked: list[str] = []
        for ids in batched(paths.file, BATCH, strict=False):
            closed = await self._closed()
            files = await self.rows.stored(list(ids))
            await self.session.commit()
            for id_, key, no_ai in files:
                path = paths.file[id_]
                if await copy_stored(self.storage, key, path, zipped) and (closed or no_ai):
                    locked.append(path)
        return sorted(locked)

    async def _reserved(
        self,
        zipped: zipfile.ZipFile,
        name: str,
        paths: Paths,
        said: dict[uuid.UUID, str],
        locked: list[str],
    ) -> None:
        def listed(parent: uuid.UUID | None) -> list[index.Listed]:
            return [
                index.Listed(paths.pages[id_].title, paths.page[id_], said[id_], below(id_))
                for id_ in paths.children.get(parent, [])
                if id_ in said
            ]

        def below(id_: uuid.UUID) -> bool:
            return any(child in said for child in paths.children.get(id_, []))

        await self._closed()
        recent = await self.rows.recent(LOGGED)
        await self.session.commit()
        root = index.root_listing(name, app_version(), locked, listed(None))
        await asyncio.to_thread(zipped.writestr, INDEX, root)
        for id_, path in paths.page.items():
            if below(id_):
                text = index.listing(path, listed(id_))
                await asyncio.to_thread(zipped.writestr, f"{path}/{INDEX}", text)
        changes: dict[tuple[date, uuid.UUID], bool] = {}
        for version in recent:
            if version.page_id in said:
                key = (version.at.astimezone(UTC).date(), version.page_id)
                changes[key] = changes.get(key, False) or version.number == 1
        lines = [
            (day, new, paths.pages[id_].title, paths.page[id_])
            for (day, id_), new in changes.items()
        ]
        await asyncio.to_thread(zipped.writestr, LOG, index.log(lines))

    async def _closed(self) -> bool:
        await require(self.session, self.actor, Action.SPACE_READ, self.space_id)
        return await PageReader(self.session).repo(self.actor).closed_to_ai(self.space_id)
