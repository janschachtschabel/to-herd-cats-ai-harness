"""One pinned file of a huggingface.co repository into a directory, checked before it is
kept: shared by `fetch_model.py` (the embedding model) and `fetch_docling.py` (Docling's
models). A file is written beside its place under a name of this process
(`<name>.<pid>-<random>.part`; one an hour old was left by a killed fetch and goes) and
renamed only once its size and its hash are the expected ones."""

import hashlib
import json
import os
import secrets
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

import httpx

from app.version import app_version

BASE = "https://huggingface.co"
STALE_SECONDS = 3600


class FetchFailed(Exception):
    def __init__(self, message: str, status: int = 1) -> None:
        super().__init__(message)
        self.status = status


class NotTheFile(FetchFailed):
    """What came is not the file the revision names (its size or hash)."""


@dataclass(frozen=True)
class Source:
    repository: str
    revision: str  # a commit


@dataclass(frozen=True)
class Expected:
    path: str
    size: int
    sha256: str | None  # an LFS file
    blob: str | None  # a git blob id (sha1 of "blob <size>\0" + content)


def _unheard(_: int) -> None:
    pass


def fetch_file(
    client: httpx.Client,
    source: Source,
    want: Expected,
    into: Path,
    *,
    pinned: str | None = None,
    came: Callable[[int], None] = _unheard,
) -> str:
    """The file below `into`, its SHA-256 answered; `pinned`: checked besides; `came`
    hears the size of every piece and ends the fetch by raising."""
    target = into / want.path
    target.parent.mkdir(parents=True, exist_ok=True)
    with _part(target) as part:
        return _download(client, source, want, part, pinned, came)


def write_manifest(target: Path, manifest: object) -> None:
    """Renamed into place too: half a manifest is never read as one."""
    with _part(target) as part:
        part.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


@contextmanager
def _part(target: Path) -> Iterator[Path]:
    """A file of this process beside `target`, renamed to it at the end; gone after any
    failure, as is what a killed fetch left of `target` an hour ago."""
    for left in target.parent.glob(f"{target.name}.*.part"):
        with suppress(FileNotFoundError):  # its own fetch renamed it meanwhile
            if time.time() - left.stat().st_mtime > STALE_SECONDS:
                left.unlink()
    part = target.with_name(f"{target.name}.{os.getpid()}-{secrets.token_hex(4)}.part")
    try:
        yield part
        os.replace(part, target)
    except BaseException:
        part.unlink(missing_ok=True)
        raise


def _download(
    client: httpx.Client,
    source: Source,
    want: Expected,
    part: Path,
    pinned: str | None,
    came: Callable[[int], None],
) -> str:
    sha256 = hashlib.sha256()
    blob = hashlib.sha1(f"blob {want.size}\0".encode(), usedforsecurity=False)
    size = 0
    url = f"{BASE}/{source.repository}/resolve/{source.revision}/{want.path}"
    with client.stream("GET", url) as answer, part.open("wb") as out:
        if answer.status_code != 200:
            raise FetchFailed(f"{want.path} answered {answer.status_code}")
        for piece in answer.iter_bytes():  # as they come: a cancel is heard at once
            size += len(piece)
            if size > want.size:
                raise NotTheFile(f"{want.path} is larger than the commit says")
            sha256.update(piece)
            blob.update(piece)
            out.write(piece)
            came(len(piece))
    digest = sha256.hexdigest()
    same = want.sha256 == digest if want.sha256 is not None else want.blob == blob.hexdigest()
    if size != want.size or not same or (pinned is not None and pinned != digest):
        raise NotTheFile(f"{want.path} does not match revision {source.revision}")
    return digest


def client(seconds: float = 60.0, proxy: str | None = None) -> httpx.Client:
    """`proxy`: the way out; None: what the environment names, as ever."""
    return httpx.Client(
        proxy=proxy,
        follow_redirects=True,  # resolve/ answers with a redirect to the CDN
        timeout=httpx.Timeout(seconds),
        headers={"User-Agent": f"to-herd-cats-ai/{app_version()}"},
    )


def sayer(command: str, out: TextIO) -> Callable[[str], None]:
    def say(line: str) -> None:
        print(f"{command}: {line}", file=out, flush=True)

    return say
