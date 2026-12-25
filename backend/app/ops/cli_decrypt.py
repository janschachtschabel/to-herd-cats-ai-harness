"""`python -m app.ops backup decrypt FILE --out ARCHIVE`: a sealed copy (`sealing.py`), as
Google Drive holds them, back into the archive it was. The recovery key is read from
standard input, never from the command line (the process list and the shell's history
would keep it). It needs no database and no setting. The archive appears under its name
only once every byte is proven, readable by its owner alone; a file already there stays."""

import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path
from secrets import token_hex
from typing import Any

from app.core.clock import Clock
from app.core.config import Settings
from app.ops.sealing import CHUNK, Opener, SealingError, parse_key


def add_command(commands: Any) -> None:
    decrypt = commands.add_parser(
        "decrypt", help="an encrypted copy from Google Drive back into an archive"
    )
    decrypt.add_argument("file", type=Path)
    decrypt.add_argument("--out", type=Path, required=True, help="the archive to write")
    decrypt.set_defaults(handler=_decrypt)


async def _decrypt(args: argparse.Namespace, settings: Settings, clock: Clock) -> int:
    typed = getpass.getpass("Recovery key: ") if sys.stdin.isatty() else sys.stdin.readline()
    try:
        await asyncio.to_thread(decrypt, args.file, args.out, parse_key(typed))
    except SealingError as problem:
        print(f"failed {problem.code}")
        return 1
    except OSError as problem:
        print(f"failed backup.io ({type(problem).__name__})")
        return 1
    print(args.out)
    return 0


def decrypt(source: Path, target: Path, key: bytes) -> None:
    if target.exists():
        raise FileExistsError(target)
    part = target.with_name(f".{target.name}.{token_hex(4)}.part")
    with source.open("rb") as sealed:
        fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb") as out:
                opener = Opener(key)
                while data := sealed.read(CHUNK):
                    out.write(opener.feed(data))
                out.write(opener.finish())
                out.flush()
                os.fsync(out.fileno())
            _place(part, target)
        finally:
            part.unlink(missing_ok=True)


def _place(part: Path, target: Path) -> None:
    """Never over a file that is there; without a hard link, which a USB stick or a
    network share may not know."""
    os.close(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
    try:
        os.replace(part, target)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
