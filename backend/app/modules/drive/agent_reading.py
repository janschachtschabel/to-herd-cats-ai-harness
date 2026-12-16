"""What an agent's Drive tools ask Google (plan M11 decisions 9, 10, 21; task 17), with no
transaction open (I5): plain values in, plain values out, never raising for Google's
sake (failures are codes, I9).

- `search(plan, accesses, text, hits)`: one page of Google's answer per request of the
  plan (`search_plan.lay_out`, at most `MAX_REQUESTS`), each through its connection;
  hits through a space's connection count only from a folder that still lies below its
  linked folder (`search.still_below`, review M11 R5-4). A hit names the oldest link
  whose folder holds it and carries its live chain up to that link's folder
  (`search_check.chain_to`, review M11 R17-3: its lock is judged on it, never on the
  stored walks alone); a hit whose chain the budget (`CHAIN_CALLS` a connection)
  leaves unjudged is dropped and the answer `truncated`. A connection Google refuses
  is noted (`refused`, told by the caller) and its requests left out (`truncated`).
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
from app.modules.drive import locks, reaching, search_check
from app.modules.drive.client import FileUnavailable
from app.modules.drive.remote import RemoteFile
from app.modules.drive.search import still_below
from app.modules.drive.search_plan import Plan, Request
from app.modules.drive.takeover import Markdown, convertible, text_of

NOT_FOUND = "drive.file_not_found"
CHAIN_CALLS = search_check.CALLS  # `files.get` a connection may spend on its hits' chains
UNAVAILABLE = "drive.conversion_unavailable"


@dataclass(frozen=True, slots=True)
class Found:
    link_id: uuid.UUID
    account_id: uuid.UUID  # the connection it came through
    file: RemoteFile
    chain: frozenset[str]  # the file and the folders up to its linked folder, live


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
    named: list[tuple[uuid.UUID, uuid.UUID, RemoteFile]] = []
    for request, file in found:
        checked = below.get(request.account_id)
        owners = [
            laid.owners[(request.account_id, p)]
            for p in file.parents
            if p in request.folders
            and (request.account_id, p) in laid.owners
            and (checked is None or p in checked)
        ]
        if owners and file.id not in seen and len(named) < hits:
            seen.add(file.id)
            named.append((min(owners), request.account_id, file))
    try:
        await _chains(laid, usable, out, named)
    except GoogleError as error:
        out.failed = error.code
    return out


async def _chains(
    laid: Plan,
    usable: Mapping[uuid.UUID, GoogleAccess],
    out: Searched,
    named: list[tuple[uuid.UUID, uuid.UUID, RemoteFile]],
) -> None:
    """Each hit with its live chain (`search_check.chain_to`, review M11 R17-3), the
    walk's budget shared by a connection's hits; a hit left unjudged is dropped and
    the answer `truncated`, a connection Google refuses meanwhile drops its hits."""
    ups: dict[uuid.UUID, search_check.Up] = {}
    refused: set[uuid.UUID] = set()
    for link_id, account_id, file in named:
        access = usable.get(account_id)
        if access is None or account_id in refused:
            out.truncated = True
            continue
        up = ups.setdefault(account_id, search_check.Up(reaching.client(access), CHAIN_CALLS))
        try:
            chain = await search_check.chain_to(up, file, laid.roots[link_id])
        except NotAuthorized as denied:
            out.refused.append((account_id, denied.code))
            refused.add(account_id)
            out.truncated = True
            continue
        if chain is None:
            out.truncated = True
            continue
        out.hits.append(Found(link_id, account_id, file, chain))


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
