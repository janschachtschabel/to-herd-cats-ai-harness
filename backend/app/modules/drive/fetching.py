"""Fetching a linked file's content once its link was opened (`LinkDetails.opening`):
what the take-over as a page (`taking_over.py`, plan M11 task 6) and the copy as an
attachment (`copying.py`, plan M5 rest task 9) share.

- `named_below(link, file_id)`: the file named below the linked folder, None for the
  linked file itself; a file named on a link to a file is 422 `drive.not_a_folder`.
- `copyable_type(mime)`: whether a file of the type has bytes of its own. Google's own
  types (documents, folders, shortcuts, …) have none: they can only be exported, and a
  copy is the file as it is.
- `Fetching.fetch(...)`: the file, its chain (`locks.chain_of`) and what `take` makes of
  it, asked with no transaction open (I5). A named file must lie below the linked folder
  now (404 `drive.file_not_found`, as for one that is not there or no longer opens);
  a connection Google refuses meanwhile is told (`tell_refused`) and answered alike;
  any other failure of Google's is 502 with its code."""

from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.access import Actor
from app.core.google_api import GoogleError, NotAuthorized
from app.modules.drive import attaching, ids, locks, reaching
from app.modules.drive.client import DriveClient, FileUnavailable
from app.modules.drive.details import Opened, not_a_folder, tell_refused
from app.modules.drive.link_models import DriveLink
from app.modules.drive.links import ProviderFailed
from app.modules.drive.remote import RemoteFile

GOOGLES_OWN = "application/vnd.google-apps."


def copyable_type(mime: str) -> bool:
    return not mime.startswith(GOOGLES_OWN)


def named_below(link: DriveLink, file_id: str | None) -> str | None:
    if file_id is None or file_id == link.file_id:
        return None
    if not link.is_folder:
        raise not_a_folder()
    return ids.file_id(file_id)


class Fetching:
    def __init__(self, session: AsyncSession, between: Callable[[], Awaitable[None]]) -> None:
        self.session = session
        self.between = between

    async def fetch[T](
        self,
        actor: Actor,
        opened: Opened,
        linked_file: str,
        named: str | None,
        take: Callable[[DriveClient, RemoteFile], Awaitable[T]],
    ) -> tuple[RemoteFile, T, frozenset[str]]:
        client = reaching.client(opened.access)
        try:
            file: RemoteFile | None = opened.file
            if named is not None:
                if not opened.file.is_folder:
                    raise not_a_folder()
                file = await client.get(named)
                if file is None:
                    raise attaching.file_not_found()
            assert file is not None
            chain = await locks.chain_of(client, file)
            if linked_file not in chain:  # a named file not below the linked folder
                raise attaching.file_not_found()
            return file, await take(client, file), chain
        except FileUnavailable:
            raise attaching.file_not_found() from None
        except NotAuthorized as refused:
            await tell_refused(self.session, actor, [(opened.account_id, refused.code)])
            await self.between()
            raise attaching.file_not_found() from None
        except GoogleError as failed:
            raise ProviderFailed(code=failed.code) from None
