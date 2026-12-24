"""Drive links as the API takes and shows them (plan M11 decision 7, task 4): a link
shows only what is stored (title, type, kind), its Google link built from the checked
id and whether the file is locked for AI elsewhere (never where); details add what
Google says now, only to whoever can open the file."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.modules.drive import ids
from app.modules.drive.browse import Browsed
from app.modules.drive.details import Details
from app.modules.drive.fetching import copyable_type
from app.modules.drive.links import Listed
from app.modules.drive.remote import RemoteFile
from app.modules.drive.search import Found
from app.modules.drive.takeover import convertible_type

FileId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,128}$")]


class DriveLinkOut(BaseModel):
    """`target`: `page` (`page_id`), `ticket` (`ticket_id`) or `space` (the space
    itself); `kind`: `file` or `folder`; `web_link`: Google's address of the file,
    built from `file_id`; `no_ai`: this link is locked for AI; `locked_elsewhere`:
    another link of the same file in the organisation is (or its page), never which;
    `via_space`: attached through the space's connection, which then serves its
    details to the space's readers; `walked_at`, `walk_truncated`: a folder's last walk
    (task 5: when, and whether it stopped with more to find), null for a file;
    `convertible`: a file of a type that can be taken over as a page now
    (`takeover.CONVERTERS`, review M11 R7-4); `copyable`: one with bytes of its own,
    which can be copied as an attachment (`fetching.copyable_type`, M5 rest task 9)."""

    id: uuid.UUID
    target: Literal["page", "ticket", "space"]
    page_id: uuid.UUID | None
    ticket_id: uuid.UUID | None
    space_id: uuid.UUID
    file_id: str
    title: str
    mime: str
    kind: Literal["file", "folder"]
    web_link: str
    no_ai: bool
    locked_elsewhere: bool
    via_space: bool
    added_by_type: Literal["user", "agent"]
    added_by_id: uuid.UUID
    created_at: datetime
    walked_at: datetime | None
    walk_truncated: bool
    convertible: bool
    copyable: bool
    version: int

    @classmethod
    def of(cls, listed: Listed) -> "DriveLinkOut":
        link = listed.link
        return cls(
            id=link.id,
            target=link.target_kind.value,
            page_id=link.page_id,
            ticket_id=link.ticket_id,
            space_id=link.space_id,
            file_id=link.file_id,
            title=link.title,
            mime=link.mime,
            kind="folder" if link.is_folder else "file",
            web_link=ids.web_link(link.file_id, link.is_folder),
            no_ai=link.no_ai,
            locked_elsewhere=listed.locked_elsewhere,
            via_space=link.via_space,
            added_by_type="agent" if link.added_by_type == "agent" else "user",
            added_by_id=link.added_by_id,
            created_at=link.created_at,
            walked_at=link.walked_at,
            walk_truncated=link.walk_truncated,
            convertible=convertible_type(link.mime, is_folder=link.is_folder),
            copyable=copyable_type(link.mime),
            version=link.version,
        )


class DriveFileOut(BaseModel):
    """What Google says of the file now (`name` may differ from the link's title)."""

    name: str
    mime: str
    is_folder: bool
    size: int | None
    modified: datetime | None

    @classmethod
    def of(cls, file: RemoteFile) -> "DriveFileOut":
        return cls(
            name=file.name,
            mime=file.mime,
            is_folder=file.is_folder,
            size=file.size,
            modified=file.modified,
        )


class DriveLinkDetailsOut(BaseModel):
    """`access` false (no connection of hers opens it, or it is gone): `file` null."""

    link: DriveLinkOut
    access: bool
    file: DriveFileOut | None

    @classmethod
    def of(cls, details: Details) -> "DriveLinkDetailsOut":
        file = DriveFileOut.of(details.file) if details.file is not None else None
        return cls(link=DriveLinkOut.of(details.listed), access=details.access, file=file)


class DriveLinkIn(BaseModel):
    """`account_id`: the connection to attach through (her own, or the space's);
    `no_ai`: lock it for AI at once."""

    model_config = ConfigDict(extra="forbid")

    account_id: uuid.UUID
    file_id: FileId
    no_ai: bool = False


class DriveLinkLockIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    no_ai: bool
    version: int


class DriveLinkVersionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int


class DriveItemOut(BaseModel):
    """A file or folder as Google gives it now (task 5: browsing and the search);
    `web_link` built from its checked id; `convertible` and `copyable` as for a link."""

    id: str
    name: str
    mime: str
    kind: Literal["file", "folder"]
    size: int | None
    modified: datetime | None
    web_link: str
    convertible: bool
    copyable: bool

    @classmethod
    def of(cls, file: RemoteFile) -> "DriveItemOut":
        return cls(
            id=file.id,
            name=file.name,
            mime=file.mime,
            kind="folder" if file.is_folder else "file",
            size=file.size,
            modified=file.modified,
            web_link=ids.web_link(file.id, file.is_folder),
            convertible=convertible_type(file.mime, is_folder=file.is_folder),
            copyable=copyable_type(file.mime),
        )


class DriveListingOut(BaseModel):
    """A page of a folder or an account; `truncated`: Google said it may miss some."""

    items: list[DriveItemOut]
    next_cursor: str | None
    truncated: bool

    @classmethod
    def of(cls, browsed: Browsed) -> "DriveListingOut":
        return cls(
            items=[DriveItemOut.of(f) for f in browsed.files],
            next_cursor=browsed.next_cursor,
            truncated=browsed.truncated,
        )


class DriveHitOut(BaseModel):
    """A file found below `link`'s folder."""

    link: DriveLinkOut
    file: DriveItemOut


class DriveSearchOut(BaseModel):
    """`truncated`: not every linked folder was searched (more than eight requests
    hold, a connection was refused, or Google said its search may miss some)."""

    items: list[DriveHitOut]
    next_cursor: str | None
    truncated: bool

    @classmethod
    def of(cls, found: Found) -> "DriveSearchOut":
        return cls(
            items=[
                DriveHitOut(link=DriveLinkOut.of(h.listed), file=DriveItemOut.of(h.file))
                for h in found.hits
            ],
            next_cursor=found.next_cursor,
            truncated=found.truncated,
        )
