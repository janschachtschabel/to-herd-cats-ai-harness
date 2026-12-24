"""What of an archive's dump a restore runs (review M9b F1): only what this code's own
schema is made of.

`pg_dump -Fc` keeps every object's definition as text in the dump's table of contents,
and `pg_restore` writes that text out unchanged, so a dump is a script chosen by
whoever made the archive. Before a restore (and in every check) the table of contents
is listed (`pg_restore --list`, from the dump's first bytes: it stops reading after the
table) and each entry judged:

- restored: tables, their data, sequences, defaults, indexes and constraints (a check
  still `NOT VALID` too) in schema `public`; functions and triggers only by the names
  our migrations give them (FUNCTIONS, TRIGGERS; `tests/test_dump_toc.py` holds them to
  the migrated schema);
- left out: grants (`ACL`, `DEFAULT ACL`; a restore never sets privileges), schema
  `public` and its comment whatever their owner (the swap makes the schema, owned by
  the schema owner, and comments it with its own marker, `swap.py`; review M9b F2-2),
  the extension plpgsql with its comment (every installation has it), and the schema
  `herd_vector` with the extension `vector` and its comment (the superuser makes them
  before the app, `stack/db_owner.py`; a restore's check asks for them,
  `restore.vector_missing`, plan M5 rest decision 16);
- anything else (another schema, another extension, a comment, a view, a rule, an
  event trigger, a function of another name ...) refuses the archive:
  `archive.dump_foreign`.

The restore then gets exactly the entries judged restorable (`--use-list`), from an
in-memory file (no scratch file on disk). An entry's text is still the archive's: an
uploaded archive is trusted like the operator's shell (docs/BACKUP.md); the other
layers are psql's `\\restrict` (`pgtools.restrict_capable`) and the swap's check that
its transaction is still its own.
"""

import asyncio
import os
import re
import shutil
from collections.abc import AsyncIterator
from contextlib import suppress
from dataclasses import dataclass

from app.ops.pgtools import ToolFailed

FOREIGN = "archive.dump_foreign"
# A dump's table of contents is a few hundred KiB; more than this is no dump of ours.
TOC_MAX_BYTES = 64 * 1024 * 1024
FUNCTIONS = frozenset(
    {
        "herd_conversation_kind_fixed",
        "herd_index_attachment",
        "herd_index_conversion",
        "herd_index_enqueue",
        "herd_index_forget",
        "herd_index_open",
        "herd_index_page",
        "herd_index_space",
        "herd_index_ticket",
        "herd_message_one_level_threads",
        "herd_message_system_only_in_threads",
        "herd_page_search_tsv",
        "herd_page_text_version",
        "herd_space_default_ticket_statuses",
        "herd_work_item_hierarchy",
        "herd_work_item_same_space",
        "herd_work_item_status_changed_at",
        "herd_work_item_text_version",
    }
)
# The functions that take arguments, as a dump names them (every other takes none).
ARGUMENTS = {
    "herd_index_enqueue": "uuid, text, uuid[], boolean",
    "herd_index_forget": "uuid, text, uuid[], boolean",
    "herd_index_open": "uuid",
}
TRIGGERS = frozenset(
    {
        "attachment_conversion_index",
        "attachment_index",
        "conversation_kind_fixed",
        "message_one_level_threads",
        "message_system_only_in_threads",
        "page_index",
        "page_search_tsv",
        "page_text_version",
        "space_default_ticket_statuses",
        "space_index",
        "work_item_hierarchy",
        "work_item_index",
        "work_item_same_space",
        "work_item_status_changed_at",
        "work_item_text_version",
    }
)
_IN_PUBLIC = (
    "TABLE DATA",
    "FK CONSTRAINT",
    "SEQUENCE OWNED BY",
    "SEQUENCE SET",
    "SEQUENCE",
    "TABLE",
    "DEFAULT",
    "INDEX",
    "CONSTRAINT",
    # A check added `NOT VALID` and not yet validated is listed on its own (R15a-1).
    "CHECK CONSTRAINT",
)
_LEFT_OUT = ("DEFAULT ACL ", "ACL ")
# Schema `public` itself (the swap makes it; after a replace, or with an owner set by
# hand, every dump names it with its owner: review M9b F2-2) and its comment (the
# swap's marker); plpgsql, which every installation has (a dump names it when it was
# dropped and created again). Taken whatever their owner, never restored.
_TAKEN_NOT_RESTORED = re.compile(
    r"(?:SCHEMA - public|COMMENT - SCHEMA public|EXTENSION - plpgsql"
    r"|COMMENT - EXTENSION plpgsql|SCHEMA - herd_vector|EXTENSION - vector"
    r"|COMMENT - EXTENSION vector)(?: \S*)?"
)
_ENTRY = re.compile(r"(\d+); \d+ \d+ (.+)")
_FUNCTION = re.compile(r"FUNCTION public (\w+)\(([^)]*)\) ")
_TRIGGER = re.compile(r"TRIGGER public \w+ (\w+) ")


@dataclass(frozen=True)
class Listing:
    """The entries to restore, as a `--use-list` file, and the dump again as a whole
    stream (the bytes the listing read, then the rest)."""

    use_list: str
    dump: AsyncIterator[bytes]


def judge(toc: str) -> str:
    """The `--use-list` file of the restorable entries of `pg_restore --list` output;
    ToolFailed(FOREIGN) if any entry is not ours."""
    kept: list[str] = []
    for line in toc.splitlines():
        if not line.strip() or line.startswith(";"):
            continue
        entry = _ENTRY.fullmatch(line)
        if entry is None:
            raise ToolFailed(FOREIGN)
        what = entry.group(2)
        if what.startswith(_LEFT_OUT) or _TAKEN_NOT_RESTORED.fullmatch(what):
            continue
        if not _ours(what):
            raise ToolFailed(FOREIGN)
        kept.append(line)
    return "\n".join(kept) + "\n"


def _ours(what: str) -> bool:
    if any(what.startswith(f"{kind} public ") for kind in _IN_PUBLIC):
        return True
    function = _FUNCTION.match(what)
    if function is not None:
        name, arguments = function.groups()
        return name in FUNCTIONS and ARGUMENTS.get(name, "") == arguments
    trigger = _TRIGGER.match(what)
    return trigger is not None and trigger.group(1) in TRIGGERS


async def list_dump(dump: AsyncIterator[bytes]) -> Listing:
    """List and judge the dump read from `dump` (ToolFailed: `restore.tool_missing`,
    FOREIGN, or `restore.pg_restore_failed` when it is no dump pg_restore can read)."""
    pg_restore = shutil.which("pg_restore")
    if pg_restore is None:
        raise ToolFailed("restore.tool_missing")
    process = await asyncio.create_subprocess_exec(
        pg_restore,
        "--list",
        env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LC_ALL": "C.UTF-8"},
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    read: list[bytes] = []
    try:
        toc = await _listed(process, dump, read)
    except BaseException:
        with suppress(ProcessLookupError):
            process.kill()
        await process.wait()
        raise
    return Listing(judge(toc), _again(read, dump))


async def _listed(
    process: asyncio.subprocess.Process, dump: AsyncIterator[bytes], read: list[bytes]
) -> str:
    stdin, stdout = process.stdin, process.stdout
    assert stdin is not None and stdout is not None  # PIPEs
    feeding = asyncio.create_task(_feed(dump, stdin, read))
    try:
        toc = await stdout.read()
        status = await process.wait()
    except BaseException:
        feeding.cancel()
        with suppress(asyncio.CancelledError):
            await feeding
        raise
    # Never cancelled once pg_restore ended: a cancel inside the dump's iterator would
    # end it, and the restore needs the rest. Its next write finds the pipe closed.
    await feeding
    if status != 0:
        raise ToolFailed("restore.pg_restore_failed", status)
    return toc.decode("utf-8", "replace")


async def _feed(dump: AsyncIterator[bytes], into: asyncio.StreamWriter, read: list[bytes]) -> None:
    size = 0
    try:
        async for chunk in dump:
            read.append(chunk)
            size += len(chunk)
            if size > TOC_MAX_BYTES:
                into.close()  # pg_restore sees the end: no dump of ours
                return
            into.write(chunk)
            await into.drain()
        into.close()
    except (BrokenPipeError, ConnectionResetError):
        pass  # pg_restore has read its table of contents


async def _again(read: list[bytes], rest: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
    while read:
        yield read.pop(0)
    async for chunk in rest:
        yield chunk
