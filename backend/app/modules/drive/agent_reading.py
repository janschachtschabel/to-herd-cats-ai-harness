"""What an agent's Drive tools ask Google (plan M11 decisions 9, 10, 21; task 17), with no
transaction open (I5): plain values in, plain values out, never raising for Google's
sake (failures are codes, I9).

- `search(plan, accesses, text, hits)`: one page of Google's answer per request of the
  plan (`search_plan.lay_out`, at most `MAX_REQUESTS`), each through its connection;
  hits through a space's connection count only from a folder that still lies below its
  linked folder (`search.still_below`, review M11 R5-4). A hit names the oldest link
  whose folder holds it. A connection Google refuses is noted (`refused`, told by the
  caller) and its requests left out (`truncated`).
- `read_file(access, account_id, linked, named, max_bytes)`: the link's file, or a file
  named below a linked folder (`named`), its chain of folders (`locks.chain_of`: only
  taken when the linked folder is in it, never by the stored walk), and its text by the
  register (`takeover.text_of`: what does not convert is
  `drive.conversion_unavailable`, before anything is read)."""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field

from app.core.errors import AppError
from app.core.google_api import GoogleAccess, GoogleError, NotAuthorized
from app.modules.drive import locks, reaching
from app.modules.drive.client import FileUnavailable
from app.modules.drive.remote import RemoteFile
from app.modules.drive.search import still_below
from app.modules.drive.search_plan import Plan, Request
from app.modules.drive.takeover import Markdown, convertible, text_of

NOT_FOUND = "drive.file_not_found"
UNAVAILABLE = "drive.conversion_unavailable"


@dataclass(frozen=True, slots=True)
class Found:
    link_id: uuid.UUID
    account_id: uuid.UUID  # the connection it came through
    file: RemoteFile


@dataclass(slots=True)
class Searched:
    hits: list[Found] = field(default_factory=list)
    refused: list[tuple[uuid.UUID, str]] = field(default_factory=list)
    truncated: bool = False
    failed: str | None = None  # a code: Google failed otherwise


@dataclass(frozen=True, slots=True)
class FileText:
    file: RemoteFile
    text: Markdown
    chain: frozenset[str]


@dataclass(frozen=True, slots=True)
class ReadFailed:
    code: str
    refused: bool = False  # Google refused the connection itself (told by the caller)


async def search(
    laid: Plan, accesses: Mapping[uuid.UUID, GoogleAccess], text: str, hits: int
) -> Searched:
    out = Searched(truncated=laid.truncated)
    found: list[tuple[Request, RemoteFile]] = []
    usable = dict(accesses)
    for request in laid.requests:
        access = usable.get(request.account_id)
        if access is None:
            out.truncated = True
            continue
        try:
            listing = await reaching.client(access, page_size=hits).search(
                text, request.folders, None
            )
        except NotAuthorized as denied:
            out.refused.append((request.account_id, denied.code))
            usable.pop(request.account_id)
            out.truncated = True
            continue
        except GoogleError as error:
            out.failed = error.code
            return out
        out.truncated = out.truncated or listing.truncated or listing.next_page is not None
        found += [(request, f) for f in listing.files]
    try:
        below, unjudged = await still_below(laid, usable, out.refused, found)
    except AppError as error:
        out.failed = error.code
        return out
    out.truncated = out.truncated or unjudged
    seen: set[str] = set()
    for request, file in found:
        checked = below.get(request.account_id)
        owners = [
            laid.owners[(request.account_id, p)]
            for p in file.parents
            if p in request.folders
            and (request.account_id, p) in laid.owners
            and (checked is None or p in checked)
        ]
        if owners and file.id not in seen and len(out.hits) < hits:
            seen.add(file.id)
            out.hits.append(Found(min(owners), request.account_id, file))
    return out


async def read_file(
    access: GoogleAccess, linked: str, named: str | None, max_bytes: int
) -> FileText | ReadFailed:
    client = reaching.client(access)
    try:
        file = await client.get(named or linked)
        if file is None:
            return ReadFailed(NOT_FOUND)
        chain = await locks.chain_of(client, file)
        if linked not in chain:  # a named file not below the linked folder
            return ReadFailed(NOT_FOUND)
        if not convertible(file):
            return ReadFailed(UNAVAILABLE)
        return FileText(file, await text_of(client, file, max_bytes), chain)
    except FileUnavailable:
        return ReadFailed(NOT_FOUND)
    except NotAuthorized as denied:
        return ReadFailed(denied.code, refused=True)
    except GoogleError as error:
        return ReadFailed(error.code)
    except AppError as error:  # the register's refusals: conversion, size
        return ReadFailed(error.code)
